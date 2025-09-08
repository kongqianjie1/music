import sys
import time
import queue
import threading
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import requests
from bs4 import BeautifulSoup
from listen_downloader import download_listen   # 你的试听下载函数
import re

# ---------- 日志队列 ----------
log_queue = queue.Queue()


def log(msg):
    log_queue.put(f"{time.strftime('%Y-%m-%d %H:%M:%S')}  {msg}")


# ---------- 搜索线程 ----------
# light_search.py
import time
import requests
from bs4 import BeautifulSoup

def search_thread(keyword: str):
    """
    轻量搜索：先访问首页拿 Cookie，再搜索，避免 403
    :param keyword: 搜索关键词
    :return: [(歌名-作者, song_id), ...]
    """
    session = requests.Session()
    # 必须 UA
    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        'Referer': 'https://www.2t58.com/'
    })

    try:
        # ① 先访问首页拿 Cookie（降速）
        time.sleep(0.8)
        resp = session.get('https://www.2t58.com/', timeout=10)
        resp.raise_for_status()

        # ② 再搜索（继续降速）
        time.sleep(1.2)
        url = f'https://www.2t58.com/so/{keyword}.html'
        resp = session.get(url, timeout=10)
        resp.raise_for_status()

        # ③ 解析结果
        soup = BeautifulSoup(resp.text, 'lxml')
        rows = soup.select('div.name a[target="_mp3"]')
        if not rows:
            return []
        return [(a.get_text(strip=True),
                 a['href'].split('/')[-1].replace('.html', '')) for a in rows]
    except Exception as e:
        print(f'[search] 失败：{e}')
        return []

# ---------- 下载线程 ----------
def download_thread(checked_items):
    total = len(checked_items)
    log(f'开始下载 {total} 首 ...')
    for idx, (title, song_id) in enumerate(checked_items, 1):
        try:
            log(f'[{idx:02}/{total:02}] {title}')
            file_name = re.sub(r'[<>:\"/\\|?*]', '-', title) + '.mp4'
            download_listen(song_id, file_name)
            log(f'✅ 已保存 → {file_name}')
        except Exception as e:
            log(f'❌ 失败：{e}')
    log('全部任务完成！')


# ---------- GUI ----------
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('音乐下载器（喜欢请为我点亮⭐）')
        self.geometry('700x500')
        self.resizable(False, False)
        self.song_list = []   # [(title, id), ...]
        self.vars = []        # [tk.IntVar, ...]
        # ---------------- 顶部搜索 ----------------
        frm_top = ttk.Frame(self)
        frm_top.pack(fill='x', padx=10, pady=10)
        ttk.Label(frm_top, text='关键词：').pack(side='left')
        self.keyword = ttk.Entry(frm_top, width=30)
        self.keyword.pack(side='left', padx=5)
        self.keyword.insert(0, '')
        ttk.Button(frm_top, text='搜索', command=self.on_search).pack(side='left', padx=5)
        ttk.Button(frm_top, text='一键下载', command=self.on_download).pack(side='left', padx=5)

        # ---------------- 歌曲列表 ----------------
        frm_mid = ttk.Frame(self)
        frm_mid.pack(fill='both', expand=True, padx=10, pady=5)
        self.canvas = tk.Canvas(frm_mid, highlightthickness=0)
        self.scroll = ttk.Scrollbar(frm_mid, orient='vertical', command=self.canvas.yview)
        self.inner = ttk.Frame(self.canvas)
        self.inner.bind('<Configure>', lambda e: self.canvas.configure(scrollregion=self.canvas.bbox('all')))
        self.canvas.create_window((0, 0), window=self.inner, anchor='nw')
        self.canvas.configure(yscrollcommand=self.scroll.set)
        self.canvas.pack(side='left', fill='both', expand=True)
        self.scroll.pack(side='right', fill='y')

        # ---------------- 调试框 ----------------
        frm_bottom = ttk.LabelFrame(self, text='调试 / 进度')
        frm_bottom.pack(fill='both', padx=10, pady=5, expand=True)
        self.log_area = scrolledtext.ScrolledText(frm_bottom, height=8, font=('Consolas', 9))
        self.log_area.pack(fill='both', padx=5, pady=5)

        # 日志刷新定时器
        self.after(200, self.poll_log)

    # ---------- 搜索 ----------
    def on_search(self):
        kw = self.keyword.get().strip()
        if not kw:
            messagebox.showwarning('提示', '关键词不能为空')
            return
        self.clear_list()
        threading.Thread(target=self._do_search, args=(kw,), daemon=True).start()

    def _do_search(self, kw):
        self.song_list = search_thread(kw)
        self.after(0, self.populate_list)

    def clear_list(self):
        for w in self.inner.winfo_children():
            w.destroy()
        self.vars.clear()

    def populate_list(self):
        for title, song_id in self.song_list:
            var = tk.IntVar()
            self.vars.append(var)
            chk = ttk.Checkbutton(self.inner, text=title, variable=var)
            chk.pack(anchor='w', padx=5, pady=2)

    # ---------- 下载 ----------
    def on_download(self):
        checked = [(title, song_id) for (title, song_id), var in zip(self.song_list, self.vars) if var.get()]
        if not checked:
            messagebox.showwarning('提示', '请先勾选要下载的歌曲')
            return
        threading.Thread(target=download_thread, args=(checked,), daemon=True).start()

    # ---------- 日志实时刷新 ----------
    def poll_log(self):
        while not log_queue.empty():
            msg = log_queue.get_nowait()
            self.log_area.insert('end', msg + '\n')
            self.log_area.see('end')
        self.after(200, self.poll_log)


# ---------- 主入口 ----------
if __name__ == '__main__':
    App().mainloop()