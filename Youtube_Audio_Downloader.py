import tkinter as tk
from tkinter import messagebox, filedialog, ttk
import yt_dlp
import os
import random
import subprocess
import sys
import traceback

# ------------------ 프로그램 이름 ------------------
program_names = [
    "YouTube 오디오 다운로더",
    "YouTube 오디오 다운로더(채찍피티 에디션)",
    "너의 튜브 소리 저장기",
    "YouTube Audio Downloader",
    "언바심보",
    "르곤 유튜브 구독",
]

# ------------------ ffmpeg 경로 자동 감지 ------------------
def get_ffmpeg_path():
    if getattr(sys, 'frozen', False):
        # exe 환경
        exe_path = os.path.join(os.path.dirname(sys.executable), "ffmpeg.exe")
        if os.path.exists(exe_path):
            return exe_path
    else:
        # Python 실행 환경
        py_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ffmpeg.exe")
        if os.path.exists(py_path):
            return py_path
    # 시스템 PATH
    for path in os.environ.get("PATH", "").split(os.pathsep):
        ff = os.path.join(path, "ffmpeg.exe")
        if os.path.exists(ff):
            return ff
    return None

ffmpeg_path = get_ffmpeg_path()
if not ffmpeg_path:
    tk.Tk().withdraw()
    messagebox.showerror("FFmpeg 없음", "ffmpeg.exe를 프로그램 폴더에 두거나 시스템 PATH에 추가해주세요.")
    sys.exit()

# ------------------ 전역 변수 ------------------
last_downloaded_file = None
window = tk.Tk()
window.title(random.choice(program_names))
window.geometry("640x520")
auto_open_folder = tk.BooleanVar(value=False)
current_bar_length = 0

# ------------------ 그래프 ------------------
graph_canvas = tk.Canvas(window, width=500, height=50, bg="white", bd=1, relief="sunken")
graph_canvas.pack(pady=10)
graph_bar = graph_canvas.create_rectangle(0, 0, 0, 50, fill="green")

def update_graph(target_length, speed):
    global current_bar_length
    step = (target_length - current_bar_length) / 5
    for _ in range(5):
        current_bar_length += step
        current_bar_length = max(0, min(500, current_bar_length))
        graph_canvas.coords(graph_bar, 0, 0, current_bar_length, 50)
        if speed > 500_000:
            color = "green"
        elif speed > 100_000:
            color = "yellow"
        else:
            color = "red"
        graph_canvas.itemconfig(graph_bar, fill=color)
        window.update_idletasks()

# ------------------ 진행 상태 ------------------
def progress_hook(d):
    global last_downloaded_file, current_bar_length
    status = d.get('status', '')
    if status == 'downloading':
        percent = d.get('_percent_str', '0%').strip()
        speed = d.get('_speed', 0)
        eta = d.get('_eta', 0)
        try:
            percent_val = float(percent.replace('%',''))
        except:
            percent_val = 0
        progress_var.set(percent_val)
        progress_label.config(text=f"진행률: {percent} | 속도: {speed/1024:.2f} KB/s | 남은 시간: {eta}s")
        target_length = min(500, speed / 1000 * 50)
        update_graph(target_length, speed)
    elif status == 'finished':
        info_dict = d.get('info_dict', {})
        title = info_dict.get('title', 'download')
        folder = os.path.dirname(d['filename'])
        final_file = os.path.join(folder, f"{title}.mp3")
        if os.path.exists(final_file):
            last_downloaded_file = final_file
        else:
            last_downloaded_file = d['filename']
        progress_var.set(100)
        progress_label.config(text="다운로드 및 변환 완료!")
        current_bar_length = 500
        graph_canvas.coords(graph_bar, 0, 0, 500, 50)
        graph_canvas.itemconfig(graph_bar, fill="green")
        open_file_btn.config(state="normal")
        open_folder_btn.config(state="normal")
        if auto_open_folder.get():
            open_folder()

# ------------------ 파일/폴더 열기 ------------------
def open_file():
    if last_downloaded_file and os.path.exists(last_downloaded_file):
        try:
            if sys.platform.startswith("win"):
                os.startfile(last_downloaded_file)
            elif sys.platform == "darwin":
                subprocess.call(["open", last_downloaded_file])
            else:
                subprocess.call(["xdg-open", last_downloaded_file])
        except Exception as e:
            messagebox.showerror("오류", f"파일 열기에 실패했습니다:\n{e}")
    elif progress_var.get() < 100:
        messagebox.showinfo("알림", "파일이 아직 다운로드 중입니다.")
    else:
        messagebox.showwarning("경고", "다운로드된 파일이 없습니다.")

def open_folder():
    if last_downloaded_file and os.path.exists(last_downloaded_file):
        folder = os.path.dirname(last_downloaded_file)
        try:
            if sys.platform.startswith("win"):
                os.startfile(folder)
            elif sys.platform == "darwin":
                subprocess.call(["open", folder])
            else:
                subprocess.call(["xdg-open", folder])
        except Exception as e:
            messagebox.showerror("오류", f"폴더 열기에 실패했습니다:\n{e}")
    elif progress_var.get() < 100:
        messagebox.showinfo("알림", "파일이 아직 다운로드 중입니다.")
    else:
        messagebox.showwarning("경고", "다운로드된 파일이 없습니다.")

# ------------------ 다운로드 ------------------
def download_audio():
    global last_downloaded_file, current_bar_length
    url = url_entry.get().strip()
    if not url:
        messagebox.showerror("오류", "유튜브 링크를 입력하세요.")
        return
    folder = filedialog.askdirectory(title="저장할 폴더 선택")
    if not folder:
        return
    last_downloaded_file = None
    current_bar_length = 0
    open_file_btn.config(state="disabled")
    open_folder_btn.config(state="disabled")
    graph_canvas.coords(graph_bar, 0, 0, 0, 50)
    ydl_opts = {
        'format': 'bestaudio/best',
        'outtmpl': os.path.join(folder, '%(title)s.%(ext)s'),
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
            'preferredquality': '192',
        }],
        'ffmpeg_location': ffmpeg_path,   # 전체 옵션에서 지정
        'progress_hooks': [progress_hook],
        'quiet': True,
    }
    try:
        status_label.config(text="🔄 다운로드 중...", fg="blue")
        window.update_idletasks()
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])
        status_label.config(text="✅ 다운로드 완료!", fg="green")
        if last_downloaded_file:
            msg = f"오디오 다운로드 완료!\n\n📂 저장 위치:\n{last_downloaded_file}"
            progress_label.config(text=f"완료: {last_downloaded_file}")
        else:
            msg = "오디오 다운로드 완료!"
        messagebox.showinfo("성공", msg)
    except Exception as e:
        status_label.config(text="❌ 오류 발생", fg="red")
        messagebox.showerror("다운로드 실패", str(e))

# ------------------ GUI 구성 ------------------
tk.Label(window, text="🎵 유튜브 링크 입력:").pack(pady=10)
url_entry = tk.Entry(window, width=60)
url_entry.pack()
tk.Button(window, text="오디오 다운로드", command=download_audio).pack(pady=15)
auto_open_check = tk.Checkbutton(window, text="다운로드 후 자동으로 폴더 열기", variable=auto_open_folder)
auto_open_check.pack(pady=5)
progress_var = tk.DoubleVar()
progress_bar = ttk.Progressbar(window, variable=progress_var, maximum=100, length=500)
progress_bar.pack(pady=5)
progress_label = tk.Label(window, text="대기 중...")
progress_label.pack()
status_label = tk.Label(window, text="", fg="black")
status_label.pack(pady=5)
open_file_btn = tk.Button(window, text="파일 열기", command=open_file, state="disabled")
open_file_btn.pack(pady=3)
open_folder_btn = tk.Button(window, text="파일 위치 열기", command=open_folder, state="disabled")
open_folder_btn.pack(pady=3)

# ------------------ 메인 루프 ------------------
def mainloop_with_error_popup():
    try:
        window.mainloop()
    except Exception:
        err_msg = traceback.format_exc()
        err_window = tk.Tk()
        err_window.withdraw()
        messagebox.showerror("치명적 오류 발생", err_msg)
        err_window.destroy()
        input("엔터를 누르면 종료됩니다...")

if __name__ == "__main__":
    mainloop_with_error_popup()
