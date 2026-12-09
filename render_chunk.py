import sys, subprocess, time
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import video
a, b, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1080x1920', '-r', '30', '-i', '-',
                      '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '15', '-pix_fmt', 'yuv420p', '-g', '30', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
t0 = time.time()
for i in range(a, b):
    p.stdin.write(video.frame_at(i / 30.0).tobytes())
p.stdin.close(); p.wait(); print('done', a, b, round(time.time() - t0), 's')
