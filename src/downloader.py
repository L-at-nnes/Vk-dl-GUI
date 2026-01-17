# VK Downloader Engine - Core download logic

import os
import re
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from bs4 import BeautifulSoup
from urllib import parse
from concurrent.futures import ThreadPoolExecutor, as_completed


class VKDownloaderEngine:
    """Core engine for downloading files from VK."""
    
    def __init__(self, file_type="pdf", threads=1, retry_count=3, timeout=30, 
                 use_database=True, db_manager=None):
        self.file_type = file_type
        self.threads = threads
        self.retry_count = retry_count
        self.timeout = timeout
        self.use_database = use_database
        self.db_manager = db_manager
        self.stop_flag = False
        self.session = None
        
        # GUI callbacks
        self.on_log = None
        self.on_file_progress = None
        self.on_overall_progress = None
        self.on_current_file = None
        self.on_complete = None
    
    def create_session(self):
        session = requests.Session()
        session.headers["User-Agent"] = (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
        )
        session.mount(
            "https://",
            HTTPAdapter(
                max_retries=Retry(
                    total=self.retry_count,
                    backoff_factor=1,
                    status_forcelist=[500, 502, 503, 504],
                    allowed_methods=["GET"],
                )
            ),
        )
        return session
    
    def log(self, message, level="normal"):
        if self.on_log:
            self.on_log(message, level)
    
    def get_page_count(self, content):
        soup = BeautifulSoup(content, "html.parser")
        div = soup.find("div", class_="pg_pages bt_pages", id="bt_pages")
        return len(div.find_all("a")) if div and len(div) != 0 else 1
    
    def find_files(self, content):
        soup = BeautifulSoup(content, "html.parser")
        return [
            "https://vk.com" + a.get("href")
            for a in soup.find_all("a", class_="page_doc_title")
        ]
    
    def extract_file_url(self, content):
        regex = rf"https:\\/\\/psv4\.userapi\.com\\/s\\/v1\\/d\\/[-\w]+\\/([^\\/]+\.{self.file_type})"
        match = re.search(regex, content)
        return match.group(0).replace("\\/", "/") if match else None
    
    def get_filename(self, url):
        return parse.unquote(parse.urlparse(url).path.split("/")[-1])
    
    def download_file(self, file_url, output_dir, source_url):
        """
        Download a single file with automatic resume support.
        
        Uses HTTP Range header to resume interrupted downloads.
        Partial downloads are saved with .part extension.
        
        Args:
            file_url: URL of the VK document page
            output_dir: Directory to save the file
            source_url: Source URL for history tracking
            
        Returns:
            'downloaded' if successful, 'skipped' if already in database, None on error
        """
        if self.stop_flag:
            return None
        
        try:
            self.log(f"Fetching: {file_url}", "detailed")
            file_page_content = self.session.get(
                file_url, timeout=self.timeout
            ).content.decode("latin-1")
            file_download_url = self.extract_file_url(file_page_content)
            
            if not file_download_url:
                self.log(f"Could not extract download URL from {file_url}", "normal")
                return None
            
            filename = self.get_filename(file_download_url)
            
            # Check database
            if self.use_database and self.db_manager:
                if self.db_manager.is_file_downloaded(file_download_url):
                    self.log(f"Skipped (already downloaded): {filename}", "normal")
                    if self.db_manager:
                        self.db_manager.add_to_history(filename, source_url, file_download_url, "skipped")
                    return "skipped"
            
            if self.on_current_file:
                self.on_current_file(filename)
            
            # Download the file with resume support
            filepath = os.path.join(output_dir, filename)
            temp_filepath = filepath + ".part"
            
            os.makedirs(output_dir, exist_ok=True)
            
            # Check for partial download
            resume_byte_pos = 0
            if os.path.exists(temp_filepath):
                resume_byte_pos = os.path.getsize(temp_filepath)
                self.log(f"Resuming from byte {resume_byte_pos} for {filename}", "detailed")
            
            # Request with Range header for resume support
            headers = {}
            if resume_byte_pos > 0:
                headers['Range'] = f'bytes={resume_byte_pos}-'
            
            response = self.session.get(
                file_download_url, 
                stream=True, 
                timeout=self.timeout, 
                headers=headers
            )
            
            # Handle 416 Range Not Satisfiable (file already complete)
            if response.status_code == 416:
                if os.path.exists(temp_filepath):
                    os.rename(temp_filepath, filepath)
                self.log(f"Downloaded: {filename} (resumed, already complete)", "minimal")
                if self.use_database and self.db_manager:
                    self.db_manager.add_downloaded_file(file_download_url, filename)
                    self.db_manager.add_to_history(filename, source_url, file_download_url, "success")
                return "downloaded"
            
            total_size = int(response.headers.get("content-length", 0))
            if response.status_code == 206:  # Partial content
                total_size += resume_byte_pos
            
            downloaded = resume_byte_pos
            
            # Write to temp file (append mode if resuming)
            mode = "ab" if resume_byte_pos > 0 else "wb"
            with open(temp_filepath, mode) as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if self.stop_flag:
                        self.log(f"Download interrupted: {filename} (saved as .part for resume)", "normal")
                        return None
                    if chunk:
                        f.write(chunk)
                        downloaded += len(chunk)
                        if total_size > 0 and self.on_file_progress:
                            self.on_file_progress(downloaded / total_size)
            
            # Rename temp file to final name on success
            if os.path.exists(temp_filepath):
                if os.path.exists(filepath):
                    os.remove(filepath)
                os.rename(temp_filepath, filepath)
            
            self.log(f"Downloaded: {filename}", "minimal")
            
            # Save to database
            if self.use_database and self.db_manager:
                self.db_manager.add_downloaded_file(file_download_url, filename)
                self.db_manager.add_to_history(filename, source_url, file_download_url, "success", downloaded)
            
            return "downloaded"
            
        except Exception as e:
            self.log(f"Error downloading {file_url}: {e}", "normal")
            if self.db_manager:
                self.db_manager.add_to_history(
                    filename if 'filename' in locals() else "unknown", 
                    source_url, 
                    file_url, 
                    "failed"
                )
            return None
    
    def download_from_url(self, url, output_dir):
        self.session = self.create_session()
        self.stop_flag = False
        downloaded_count = 0
        skipped_count = 0
        
        try:
            self.log(f"Fetching: {url}", "normal")
            response = self.session.get(url, timeout=self.timeout)
            content = response.content.decode("latin-1")
            
            page_count = self.get_page_count(content)
            self.log(f"Found {page_count} pages", "normal")
            
            # Collect all file URLs
            all_file_urls = []
            for page in range(1, page_count + 1):
                if self.stop_flag:
                    break
                    
                page_url = f"{url}?offset={(page - 1) * 20}"
                self.log(f"Scraping page {page}/{page_count}", "detailed")
                
                page_content = self.session.get(page_url, timeout=self.timeout).content.decode("latin-1")
                file_urls = self.find_files(page_content)
                all_file_urls.extend(file_urls)
            
            total_files = len(all_file_urls)
            self.log(f"Found {total_files} files", "minimal")
            
            if total_files == 0:
                self.log("No files found", "minimal")
                if self.on_complete:
                    self.on_complete(0, 0)
                return
            
            # Download files with thread pool
            with ThreadPoolExecutor(max_workers=self.threads) as executor:
                futures = {
                    executor.submit(self.download_file, file_url, output_dir, url): file_url
                    for file_url in all_file_urls
                }
                
                completed = 0
                for future in as_completed(futures):
                    if self.stop_flag:
                        break
                    
                    result = future.result()
                    if result == "downloaded":
                        downloaded_count += 1
                    elif result == "skipped":
                        skipped_count += 1
                    
                    completed += 1
                    if self.on_overall_progress:
                        self.on_overall_progress(completed / total_files)
            
            self.log(f"Complete: {downloaded_count} downloaded, {skipped_count} skipped", "minimal")
            
        except Exception as e:
            self.log(f"Error: {e}", "minimal")
        
        if self.on_complete:
            self.on_complete(downloaded_count, skipped_count)
    
    def stop(self):
        self.stop_flag = True
