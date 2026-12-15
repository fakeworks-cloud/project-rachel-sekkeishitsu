#!/usr/bin/env python3
"""Muse Preserve 0.1.0-rc2. Local POSIX daily Markdown only, no network or pruning."""
import zlib, argparse, datetime, hashlib, json, os, re, stat, sys, uuid, zipfile
from pathlib import Path
from contextlib import contextmanager

DAILY = re.compile(r'(dreams|memory)/[0-9]{4}-[0-9]{2}-[0-9]{2}\.md')
MAX_FILE, MAX_TOTAL = 2*1024**2, 64*1024**2
SECRET = re.compile(rb'(?i)(-----BEGIN [^\n]*PRIVATE KEY|Bearer\s+\S+|\b(?:password|api[_-]?key|access[_-]?token|secret)\s*[:=]\s*\S+|\bsk-[A-Za-z0-9_-]{16,}|\bAKIA[A-Z0-9]{16}|https?://[^/\s:]+:[^/\s]+@)')
MORE_SECRET = re.compile(rb'(?:ghp_[A-Za-z0-9]{20,}|xoxb-[A-Za-z0-9-]{10,}|AIza[A-Za-z0-9_-]{35}|eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+)')

def valid_date(key):
    try:
        datetime.date.fromisoformat(key.rsplit('/',1)[1][:-3])
        return True
    except ValueError:
        return False

def require(ok):
    if not ok:
        raise ValueError('invalid input or verification failed')

def digest(data):
    return hashlib.sha256(data).hexdigest()

def signature(st):
    return st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns

@contextmanager
def regular(path, parent=None):
    fd=os.open(path, os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK, dir_fd=parent)
    with os.fdopen(fd,'rb') as f:
        start=os.fstat(fd)
        require(stat.S_ISREG(start.st_mode))
        yield f
        require(signature(start)==signature(os.fstat(fd)))

def scan(root):
    data, issues, total = {}, [], 0
    for kind in ('dreams','memory'):
        count=0
        try:
            directory=os.open(root/kind,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
        except OSError:
            issues.append(kind+':unavailable')
            continue
        try:
            before=signature(os.fstat(directory))
            for name in sorted(os.listdir(directory)):
                key=kind+'/'+name
                if not DAILY.fullmatch(key):
                    continue
                if not valid_date(key):
                    issues.append(key+":invalid-date")
                    continue
                try:
                    with regular(name,directory) as f:
                        raw=f.read(MAX_FILE+1)
                    require(0<len(raw)<=MAX_FILE and b'\0' not in raw)
                    require(raw.decode('utf8').strip() and not SECRET.search(raw) and not MORE_SECRET.search(raw))
                except (OSError,ValueError):
                    issues.append(key+':excluded-or-unstable')
                    continue
                total+=len(raw)
                require(total<=MAX_TOTAL)
                data[key]=raw
                count+=1
            if before!=signature(os.fstat(directory)):
                issues.append(kind+':directory-changed')
        finally:
            os.close(directory)
        if not count:
            issues.append(kind+':no-daily-files')
    return data,issues

def read_zip(path, strict=False):
    found, total = {},0
    with regular(path) as f, zipfile.ZipFile(f) as z:
        entries=z.infolist()
        strict = strict or any(i.filename=="manifest.json" for i in entries)
        prefix=None
        for item in entries:
            k=item.filename
            if not strict and not DAILY.fullmatch(k):
                top,sep,tail=k.partition('/')
                if sep and DAILY.fullmatch(tail):
                    require(top not in ('','.','..') and '\\' not in top and ':' not in top)
                    require(prefix is None or prefix==top)
                    prefix=top
                    k=tail
                else:
                    require(not re.search(r'/(dreams|memory)/[0-9]{4}-[0-9]{2}-[0-9]{2}\.md$',k))
                    continue
            elif not DAILY.fullmatch(k):
                require(k=='manifest.json')
                continue
            else:
                require(prefix in (None,''))
                prefix=''
            require(valid_date(k))
            require(k not in found and 0<item.file_size<=MAX_FILE)
            total+=item.file_size
            require(total<=MAX_TOTAL)
            found[k]=digest(z.read(item))
        require(found)
        if strict:
            require(len(z.infolist())==len(found)+1 and z.getinfo('manifest.json').file_size<=MAX_FILE)
            m=json.loads(z.read('manifest.json'))
            require(isinstance(m,dict) and m.get('format')=='muse-preserve-1' and m.get('files')==found)
            require(isinstance(m.get('issues'),list) and isinstance(m.get('diff'),dict))
            require(all(isinstance(v,list) for v in m['diff'].values()))
            return m
    return found

def snapshot(root,store,baseline=None):
    root=root.resolve(strict=True)
    require(root.is_dir() and not store.is_symlink())
    store=store.resolve()
    for kind in ('dreams','memory'):
        require(store!=root/kind and root/kind not in store.parents)
    require(store!=root)
    for directory in reversed((store,*store.parents)):
        if not directory.exists():
            directory.mkdir(mode=0o700,exist_ok=True)
    st=store.lstat()
    require(stat.S_ISDIR(st.st_mode) and st.st_uid==os.getuid() and not st.st_mode&0o077)
    data,issues=scan(root)
    require(data)
    now={k:digest(v) for k,v in data.items()}
    diff={}
    if baseline is None:
        issues.append('baseline-not-selected')
    else:
        try:
            old=read_zip(baseline,True)['files'] if baseline.name.startswith('preserve-') else read_zip(baseline)
            if isinstance(old.get('files'),dict):old=old['files']
            for kind in ('dreams','memory'):
                if not any(k.startswith(kind+'/') for k in old):
                    issues.append(kind+':no-reference')
            diff=dict(missing=sorted(old.keys()-now.keys()),added=sorted(now.keys()-old.keys()),
                      changed=sorted(k for k in old.keys()&now.keys() if old[k]!=now[k]))
        except (OSError,ValueError,zipfile.BadZipFile,RuntimeError,EOFError,zlib.error):
            issues.append('baseline-unreadable')
    stamp=datetime.datetime.now(datetime.timezone.utc)
    m=dict(format='muse-preserve-1',created_utc=stamp.isoformat(),files=now,issues=issues,diff=diff)
    path=store/('preserve-'+stamp.strftime('%Y%m%dT%H%M%SZ')+'-'+uuid.uuid4().hex+'.zip')
    partial=path.with_suffix(".zip.partial")
    with os.fdopen(os.open(partial,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600),'wb') as f:
        with zipfile.ZipFile(f,'w',compression=zipfile.ZIP_DEFLATED) as z:
            for key,raw in data.items():z.writestr(key,raw)
            z.writestr('manifest.json',json.dumps(m,sort_keys=True))
        f.flush()
        os.fsync(f.fileno())
    require(read_zip(partial,True)==m)
    # Publish only verified bytes. link fails if the final name exists.
    os.link(partial,path)
    partial.unlink()
    require(read_zip(path,True)==m)
    return path,m

def zip_hash(path):
    h=hashlib.sha256()
    with regular(path) as f:
        for block in iter(lambda:f.read(65536),b''):
            h.update(block)
    return h.hexdigest()

class Parser(argparse.ArgumentParser):
    def error(self,message):
        self.print_usage(sys.stderr)
        self.exit(1,'Invalid arguments. See --help.\n')

def main():
    p=Parser(description=__doc__)
    p.add_argument('--root',type=Path,default=Path.home())
    p.add_argument('--store',type=Path)
    p.add_argument('--baseline',type=Path)
    p.add_argument('--verify',type=Path)
    a=p.parse_args()
    if a.verify:
        require(not a.store and not a.baseline)
        m=read_zip(a.verify,True)
        path=a.verify
        print('ZIP verification OK (integrity only)')
    else:
        require(a.store)
        path,m=snapshot(a.root,a.store,a.baseline)
        print('Local ZIP saved and read back:',path)
    print('files:',len(m['files']),'issues:',len(m['issues']),'difference counts:',{k:len(v) for k,v in m['diff'].items()})
    print('ZIP SHA-256:',zip_hash(path))
    for k,values in [('issues',m['issues'])]+[(k,m['diff'].get(k,[])) for k in ('missing','added','changed')]:
        for value in values:
            print(k,json.dumps(value,ensure_ascii=True))
    if m['issues'] or m['diff'].get('missing'):
        print('WARNING: missing files or incomplete coverage.')
    elif any(m['diff'].values()):
        print('CHANGES: added or edited files. Check whether expected.')
    if m['issues'] or any(m['diff'].values()):
        print('Review manifest.json locally. Keep previous copies.')
        return 2
    return 0

if __name__=='__main__':
    try:sys.exit(main())
    except Exception as e:
        print('NOT VERIFIED:',type(e).__name__,file=sys.stderr)
        sys.exit(1)
