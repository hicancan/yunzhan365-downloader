import re
import os
import shutil
from io import BytesIO
from urllib.parse import urlparse, urljoin
from concurrent.futures import ThreadPoolExecutor, as_completed

from PIL import Image
from tqdm import tqdm

from yunzhan.utils import get_robust_session


class YunZhanDownloader:
    """
    云展网 (Yunzhan365) 电子书多线程下载引擎。
    包含自动网络重试、并发下载、以及基于 tqdm 的终端进度条显示。
    """
    def __init__(self, book_url, output_dir="output", max_workers=10):
        self.book_url = book_url.strip()
        self.output_dir = output_dir
        self.max_workers = max_workers
        self.session = get_robust_session(retries=3)
        
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36",
            "Referer": self.book_url
        })

    def _get_config_url(self):
        parsed_url = urlparse(self.book_url)
        path_parts = parsed_url.path.split('/')
        if path_parts[-1].endswith('.html'):
            path_parts[-1] = 'javascript/config.js'
        else:
            path_parts.append('javascript/config.js')
            
        new_path = "/".join(path_parts)
        return urlparse(self.book_url)._replace(path=new_path).geturl()
    
    def _extract_book_id(self):
        parts = urlparse(self.book_url).path.strip('/').split('/')
        if len(parts) >= 2:
            return f"{parts[0]}_{parts[1]}"
        return "unknown_book"

    def _download_single_image(self, img_url, temp_file_path):
        """线程池 worker 函数，下载单张突破并保存至临时路径"""
        img_response = self.session.get(img_url, timeout=15)
        img_response.raise_for_status()
        
        with open(temp_file_path, "wb") as f:
            f.write(img_response.content)
            
        return temp_file_path

    def download(self):
        try:
            config_url = self._get_config_url()
            print(f"[*] 发现书籍：{self.book_url}")
            
            # 使用健壮的 session 请求配置
            response = self.session.get(config_url, timeout=10)
            response.raise_for_status()
            
            pattern = r'"n":\["(.*?)"\]'
            matches = re.findall(pattern, response.text)
            
            if not matches:
                print("[-] 解析失败，未能找到该书的页面映射数据。")
                return False
                
            total_pages = len(matches)
            
            book_id = self._extract_book_id()
            temp_dir = os.path.join(self.output_dir, f"temp_{book_id}")
            if not os.path.exists(temp_dir):
                os.makedirs(temp_dir)
            
            download_tasks = []
            final_image_paths = [None] * total_pages

            print(f"[*] 开启 {self.max_workers} 个并发线程下载高清影像 (共 {total_pages} 页)...")
            
            # 创建线程池并发下载所有图片
            with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
                # 提交所有任务
                future_to_index = {}
                for i, match in enumerate(matches):
                    img_path = match.replace("\\/", "/")
                    img_url = urljoin(self.book_url, img_path)
                    temp_file = os.path.join(temp_dir, f"page_{i+1:04d}.webp")
                    future = executor.submit(self._download_single_image, img_url, temp_file)
                    future_to_index[future] = i

                # 使用 tqdm 渲染进度条包裹执行期货列表
                with tqdm(total=total_pages, desc="下载进度", unit="页", bar_format="{l_bar}{bar:40}{r_bar}") as pbar:
                    for future in as_completed(future_to_index):
                        idx = future_to_index[future]
                        try:
                            downloaded_path = future.result()
                            final_image_paths[idx] = downloaded_path
                        except Exception as exc:
                            print(f"\n[-] 第 {idx+1} 页下载失败并耗尽所有重试次数: {exc}")
                        finally:
                            pbar.update(1)

            # 过滤掉下载失败返回 None 的项
            successful_paths = [path for path in final_image_paths if path]
            
            if not successful_paths:
                print("[-] 未获取到任何有效图片。")
                return False

            print(f"[*] 所有图片下载完成。正在渲染合成 PDF 文档 ...")
            
            # 加载并转换所有已下载的本地图片
            image_list = []
            for img_path in successful_paths:
                img = Image.open(img_path).convert("RGB")
                image_list.append(img)
                
            final_pdf_path = os.path.join(self.output_dir, f"{book_id}.pdf")
            image_list[0].save(
                final_pdf_path, 
                save_all=True, 
                append_images=image_list[1:],
                resolution=100.0
            )
            print(f"[+] ✨ 处理成功！全书已保存至: {final_pdf_path}\n")

            # 自动清除产生的临时图片大文件缓存
            try:
                shutil.rmtree(temp_dir)
            except Exception as e:
                pass
                
            return True

        except Exception as e:
            print(f"[-] 严重失败: {e}")
            return False
