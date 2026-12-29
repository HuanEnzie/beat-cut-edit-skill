"""Trộn nhạc với vài câu tiếng thật (bình luận, khán giả), nhạc tự nhỏ lại khi có tiếng.
    python mix.py config.json      đọc "music", "voice", ghi ra "audio"
"voice": [{"src": "tran.mp4", "from": 215.03, "len": 2.3, "at": 375, "gain": 2.3}]   at = khung hình bắt đầu; "duck" = mức nhạc còn lại (mặc định 0.5)"""
import sys, json, subprocess
c = json.load(open(sys.argv[1], encoding='utf8')); V = c.get('voice', []); N = c.get('cuts', [540])[-1]/30; D = c.get('duck', .5)
spans = sorted((v['at']/30, v['at']/30+v['len']) for v in V); M = []
for s, e in spans:                       # gộp các câu sát nhau để nhạc không phập phồng
    if M and s-M[-1][1] < .4: M[-1][1] = max(e, M[-1][1])
    else: M.append([s, e])
duck = '+'.join(f'min(1,max(0,(t-{s-.1:.3f})/0.1))*min(1,max(0,({e:.3f}-t)/0.2))' for s, e in M) or '0'
cmd = ['ffmpeg', '-nostdin', '-v', 'error', '-y', '-i', c['music']]; F = [f"[0:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{N},volume='1-{1-D}*({duck})':eval=frame[m]"]
for i, v in enumerate(V, 1):
    cmd += ['-ss', str(v['from']), '-t', str(v['len']), '-i', v['src']]
    F.append(f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,volume={v.get('gain', 2)},afade=t=in:d=0.04,afade=t=out:st={max(0, v['len']-.2):.3f}:d=0.2,adelay={round(v['at']/30*1000)}:all=1[v{i}]")
F.append('[m]'+''.join(f'[v{i}]' for i in range(1, len(V)+1))+f'amix=inputs={len(V)+1}:normalize=0:duration=first,alimiter=limit=0.85:level=0[o]')
subprocess.run(cmd+['-filter_complex', ';'.join(F), '-map', '[o]', '-t', f'{N}', '-c:a', 'aac', '-b:a', '224k', c['audio']], check=True); print('OK', c['audio'])
