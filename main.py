import os
import argparse
from yunzhan.downloader import YunZhanDownloader

BOOKS_FILE = "books.txt"
OUTPUT_DIR = "output"

def process_file(file_path, output_dir, max_workers):
    if not os.path.exists(file_path):
        print(f"[-] 未找到书籍列表文件 {file_path}。")
        return

    with open(file_path, "r", encoding="utf-8") as f:
        urls = [line.strip() for line in f if line.strip() and not line.startswith('#')]

    if not urls:
        print(f"[-] {file_path} 中没有任何有效链接。")
        return

    print(f"[*] 从 {file_path} 中识别到 {len(urls)} 本电子书。\n")

    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    success_count = 0
    for idx, url in enumerate(urls, 1):
        print(f"====== [ 任务 {idx}/{len(urls)} ] ======")
        downloader = YunZhanDownloader(url, output_dir=output_dir, max_workers=max_workers)
        if downloader.download():
            success_count += 1

    print("=" * 60)
    print(f"[*] 批量大盘点：全部任务执行完毕！成功 {success_count}/{len(urls)} 本。")
    print("=" * 60)

def main():
    parser = argparse.ArgumentParser(description="Yunzhan365 电子书超高速并发下载器 (V2.0)")
    
    # 互斥参数组：要么提供单一URL，要么提供文本文件
    group = parser.add_mutually_exclusive_group()
    group.add_argument("-u", "--url", type=str, help="直接指定单本电子书的 URL 进行下载")
    group.add_argument("-f", "--file", type=str, default=BOOKS_FILE, help=f"指定包含批量 URL 列表的文本文件路径 (默认: {BOOKS_FILE})")
    
    # 通用参数
    parser.add_argument("-o", "--output", type=str, default=OUTPUT_DIR, help=f"指定 PDF 最终生成的保存目录 (默认: {OUTPUT_DIR})")
    parser.add_argument("-t", "--threads", type=int, default=10, help="指定单本书抓取时的并发线程数 (默认: 10)")

    args = parser.parse_args()

    print("=" * 60)
    print("      云展网 (Yunzhan365) 电子书超高速下载器 V2.0")
    print("=" * 60)

    # 如果有特定 URL 则只单独下载
    if args.url:
        print(f"[*] [单兵模式] 目标URL: {args.url}")
        if not os.path.exists(args.output):
            os.makedirs(args.output)
        downloader = YunZhanDownloader(args.url, output_dir=args.output, max_workers=args.threads)
        downloader.download()
    else:
        # 如果没有单独 URL，就在批量预设文件里跑
        print("[*] [批量模式]")
        process_file(args.file, args.output, args.threads)

if __name__ == "__main__":
    main()
