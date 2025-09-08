# listen_downloader.py
import os
import requests

def download_listen(song_id: str,
                    save_name: str = None,
                    timeout: int = 10) -> str:
    """
    下载 2t58 试听直链（免口令）
    :param song_id: 页面里的 id，如 eG52c3h3d2R2
    :param save_name: 保存文件名，None 则自动命名
    :param timeout: 请求超时
    :return: 文件绝对路径
    """
    if save_name is None:
        save_name = f'{song_id}.mp4'

    session = requests.Session()
    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (Linux; Android 6.0; Nexus 5) AppleWebKit/537.36',
        'X-Requested-With': 'XMLHttpRequest'
    })

    # ① 拿 Cookie
    session.get(f'https://www.2t58.com/song/{song_id}.html', timeout=timeout)

    # ② 取试听直链
    api = 'https://www.2t58.com/js/play.php'
    r = session.post(api, data={'id': song_id, 'type': 'music'}, timeout=timeout)
    r.raise_for_status()
    data = r.json()
    listen_url = data['url']
    if not listen_url:
        raise RuntimeError('接口未返回试听链接')

    # ③ 下载音频
    with session.get(listen_url, stream=True, timeout=timeout) as audio:
        audio.raise_for_status()
        with open(save_name, 'wb') as f:
            for chunk in audio.iter_content(1024):
                if chunk:
                    f.write(chunk)

    return os.path.abspath(save_name)


