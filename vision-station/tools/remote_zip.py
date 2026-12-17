"""List / extract members of a remote zip via HTTP Range requests (read-only, no full download)."""
import io, sys, json, urllib.request, zipfile, re
class RangeFile(io.RawIOBase):
    def __init__(self, url):
        self.url = url; self.pos = 0
        req = urllib.request.Request(url, method='HEAD'); 
        with urllib.request.urlopen(req) as r: self.size = int(r.headers['Content-Length']); self.url = r.url
    def seekable(self): return True
    def readable(self): return True
    def tell(self): return self.pos
    def seek(self, off, whence=0):
        self.pos = off if whence == 0 else (self.pos + off if whence == 1 else self.size + off); return self.pos
    def readinto(self, b):
        if self.pos >= self.size: return 0
        end = min(self.size, self.pos + len(b)) - 1
        req = urllib.request.Request(self.url, headers={'Range': 'bytes=%d-%d' % (self.pos, end)})
        with urllib.request.urlopen(req) as r: data = r.read()
        b[:len(data)] = data; self.pos += len(data); return len(data)
def open_zip(url): return zipfile.ZipFile(io.BufferedReader(RangeFile(url), buffer_size=1 << 20))
if __name__ == '__main__':
    z = open_zip(sys.argv[1]); pat = re.compile(sys.argv[2]) if len(sys.argv) > 2 else None
    names = z.namelist(); print('members', len(names))
    out = sys.argv[3] if len(sys.argv) > 3 else None
    for i in z.infolist():
        if pat and not pat.search(i.filename): continue
        print(i.file_size, i.filename)
        if out: z.extract(i, out)
