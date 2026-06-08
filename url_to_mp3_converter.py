import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext
import os
import subprocess
import threading
import requests
from pathlib import Path
from urllib.parse import urlparse

SUPPORTED_EXTENSIONS = (".mp4", ".mkv", ".avi", ".mov", ".wav", ".aac", ".flac", ".m4a", ".webm", ".mp3")

class URLToMP3Converter:
    def __init__(self, root):
        self.root = root
        self.root.title("URL to MP3 Converter")
        self.root.geometry("700x600")
        self.root.resizable(True, True)
        
        self.urls_list = []
        self.stop_conversion = False
        
        self.setup_ui()
    
    def setup_ui(self):
        # Top frame for folder selection
        top_frame = tk.Frame(self.root)
        top_frame.pack(pady=10, padx=10, fill=tk.X)
        
        tk.Label(top_frame, text="Output Folder:").pack(side=tk.LEFT)
        self.folder_var = tk.StringVar(value=r"C:\python\project_mp3\MP3")
        tk.Entry(top_frame, textvariable=self.folder_var, width=50).pack(side=tk.LEFT, padx=5)
        tk.Button(top_frame, text="Browse", command=self.select_folder).pack(side=tk.LEFT)
        
        # URLs input frame
        urls_frame = tk.LabelFrame(self.root, text="URLs (one per line)", padx=10, pady=10)
        urls_frame.pack(pady=10, padx=10, fill=tk.BOTH, expand=True)
        
        self.urls_text = scrolledtext.ScrolledText(urls_frame, height=12, width=80)
        self.urls_text.pack(fill=tk.BOTH, expand=True)
        
        # Load URLs button
        load_frame = tk.Frame(self.root)
        load_frame.pack(pady=5)
        
        tk.Button(load_frame, text="Load URLs from File", command=self.load_urls_from_file, bg="#4CAF50", fg="white").pack(side=tk.LEFT, padx=5)
        tk.Button(load_frame, text="Clear", command=lambda: self.urls_text.delete(1.0, tk.END)).pack(side=tk.LEFT, padx=5)
        
        # Control buttons frame
        button_frame = tk.Frame(self.root)
        button_frame.pack(pady=10)
        
        self.convert_btn = tk.Button(button_frame, text="Convert All to MP3", command=self.start_conversion, bg="#2196F3", fg="white", padx=20, pady=10)
        self.convert_btn.pack(side=tk.LEFT, padx=5)
        
        self.stop_btn = tk.Button(button_frame, text="Stop", command=self.stop_conversion_process, bg="#f44336", fg="white", padx=20, pady=10, state=tk.DISABLED)
        self.stop_btn.pack(side=tk.LEFT, padx=5)
        
        # Status frame
        status_frame = tk.Frame(self.root)
        status_frame.pack(pady=10, padx=10, fill=tk.X)
        
        self.status_label = tk.Label(status_frame, text="Ready", fg="#2196F3", font=("Arial", 10, "bold"))
        self.status_label.pack()
        
        self.progress_label = tk.Label(status_frame, text="", fg="#666")
        self.progress_label.pack()
    
    def select_folder(self):
        folder = filedialog.askdirectory()
        if folder:
            self.folder_var.set(folder)
    
    def load_urls_from_file(self):
        try:
            file_path = filedialog.askopenfilename(
                title="Select URLs file",
                filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
            )
            if file_path:
                with open(file_path, 'r', encoding='utf-8') as f:
                    urls = f.read()
                self.urls_text.delete(1.0, tk.END)
                self.urls_text.insert(1.0, urls)
                messagebox.showinfo("Success", f"Loaded URLs from {os.path.basename(file_path)}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load file: {str(e)}")
    
    def get_filename_from_url(self, url):
        """Extract filename from URL or generate one"""
        try:
            parsed = urlparse(url)
            filename = os.path.basename(parsed.path)
            if filename:
                return filename
        except:
            pass
        return "downloaded_media"
    
    def download_file(self, url, output_path):
        """Download file from URL"""
        try:
            response = requests.get(url, stream=True, timeout=30)
            response.raise_for_status()
            
            total_size = int(response.headers.get('content-length', 0))
            downloaded = 0
            
            with open(output_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if self.stop_conversion:
                        return False
                    if chunk:
                        f.write(chunk)
                        downloaded += len(chunk)
                        if total_size:
                            progress = (downloaded / total_size) * 100
                            self.progress_label.config(text=f"Downloading: {progress:.1f}%")
                            self.root.update_idletasks()
            
            return True
        except Exception as e:
            raise Exception(f"Download failed: {str(e)}")
    
    def convert_to_mp3(self, input_file, output_file):
        """Convert media file to MP3"""
        try:
            cmd = [
                "ffmpeg",
                "-y",
                "-i", input_file,
                "-vn",
                "-ar", "44100",
                "-ac", "2",
                "-b:a", "192k",
                output_file
            ]
            subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
            return True
        except subprocess.CalledProcessError as e:
            raise Exception(f"FFmpeg conversion failed: {str(e)}")
        except FileNotFoundError:
            raise Exception("FFmpeg not found. Please install FFmpeg: https://ffmpeg.org/download.html")
    
    def process_urls(self):
        """Main conversion process"""
        output_folder = self.folder_var.get().strip()
        
        if not output_folder:
            messagebox.showerror("Error", "Select output folder first")
            self.convert_btn.config(state=tk.NORMAL)
            self.stop_btn.config(state=tk.DISABLED)
            return
        
        # Create output folder if it doesn't exist
        os.makedirs(output_folder, exist_ok=True)
        
        # Get URLs from text widget
        urls_text = self.urls_text.get(1.0, tk.END).strip().split('\n')
        urls = [url.strip() for url in urls_text if url.strip()]
        
        if not urls:
            messagebox.showerror("Error", "No URLs provided")
            self.convert_btn.config(state=tk.NORMAL)
            self.stop_btn.config(state=tk.DISABLED)
            return
        
        total = len(urls)
        success = 0
        failed = []
        
        for i, url in enumerate(urls, start=1):
            if self.stop_conversion:
                messagebox.showinfo("Stopped", f"Conversion stopped at {i-1}/{total}")
                break
            
            self.status_label.config(text=f"Processing {i}/{total}: {url[:60]}...")
            self.progress_label.config(text="Downloading...")
            self.root.update_idletasks()
            
            try:
                # Generate filenames
                base_filename = self.get_filename_from_url(url)
                base_name = os.path.splitext(base_filename)[0]
                temp_file = os.path.join(output_folder, f"temp_{base_name}")
                output_file = os.path.join(output_folder, f"{base_name}.mp3")
                
                # Download file
                self.download_file(url, temp_file)
                
                if not self.stop_conversion:
                    self.progress_label.config(text="Converting to MP3...")
                    self.root.update_idletasks()
                    
                    # Convert to MP3
                    self.convert_to_mp3(temp_file, output_file)
                    
                    # Clean up temp file
                    if os.path.exists(temp_file):
                        os.remove(temp_file)
                    
                    success += 1
            except Exception as e:
                failed.append((url, str(e)))
                self.progress_label.config(text=f"Error: {str(e)}")
                self.root.update_idletasks()
        
        self.convert_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)
        self.status_label.config(text="Ready")
        self.progress_label.config(text="")
        
        # Show results
        result_msg = f"Converted {success}/{total} files.\nOutput folder: {output_folder}"
        if failed:
            result_msg += f"\n\nFailed URLs ({len(failed)}):\n"
            for url, error in failed[:5]:  # Show first 5 errors
                result_msg += f"• {url}\n  Error: {error}\n"
            if len(failed) > 5:
                result_msg += f"\n... and {len(failed) - 5} more"
        
        messagebox.showinfo("Done", result_msg)
    
    def start_conversion(self):
        """Start conversion in a separate thread"""
        self.stop_conversion = False
        self.convert_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        threading.Thread(target=self.process_urls, daemon=True).start()
    
    def stop_conversion_process(self):
        """Stop the conversion process"""
        self.stop_conversion = True
        self.stop_btn.config(state=tk.DISABLED)

if __name__ == "__main__":
    root = tk.Tk()
    app = URLToMP3Converter(root)
    root.mainloop()
