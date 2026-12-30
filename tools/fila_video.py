"""Fila local para montar trechos autorizados, sem rede nem publicação."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sqlite3
import subprocess
import tempfile
import time

TIMEOUT = 180


def connect(folder):
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    db = sqlite3.connect(folder/"fila.db")
    db.row_factory = sqlite3.Row
    db.execute("""CREATE TABLE IF NOT EXISTS jobs (
        id TEXT PRIMARY KEY, payload TEXT NOT NULL, status TEXT NOT NULL,
        attempts INTEGER NOT NULL DEFAULT 0, progress INTEGER NOT NULL DEFAULT 0,
        started REAL, error TEXT)""")
    return db


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def enqueue(db, source, segments):
    source = source.resolve(strict=True)
    if source.suffix.lower() not in (".mp4",".webm",".mov") or not source.is_file():
        raise ValueError("Use um vídeo próprio local.")
    if not 1 <= len(segments) <= 32:
        raise ValueError("Escolha entre 1 e 32 trechos.")
    for start,end in segments:
        if not all(type(t) in (int,float) and math.isfinite(t) for t in (start,end)) or not 0<=start<end:
            raise ValueError("Intervalo inválido.")
    if sum(b-a for a,b in segments)>180:
        raise ValueError("Limite de três minutos por montagem.")
    payload=json.dumps(dict(path=str(source),hash=digest(source),segments=segments))
    ident=hashlib.sha256(payload.encode()).hexdigest()[:24]
    with db:
        db.execute("INSERT OR IGNORE INTO jobs (id,payload,status) VALUES (?,?,'pending')",(ident,payload))
    return ident


def claim(db):
    with db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("""UPDATE jobs SET status=CASE WHEN attempts<2 THEN 'retrying' ELSE 'failed' END,
                    error='Execução interrompida' WHERE status='running' AND started<?""",
                   (time.time()-TIMEOUT-30,))
        row=db.execute("""SELECT * FROM jobs WHERE status IN ('pending','retrying')
                          AND NOT EXISTS (SELECT 1 FROM jobs WHERE status='running')
                          ORDER BY rowid LIMIT 1""").fetchone()
        if row:
            db.execute("""UPDATE jobs SET attempts=attempts+1, status='running',
                       progress=0, started=?, error=NULL WHERE id=?""",(time.time(),row["id"]))
        return row


def cancel(db,ident):
    with db:
        return db.execute("""UPDATE jobs SET status='cancelled' WHERE id=?
            AND status IN ('running','retrying','pending')""",(ident,)).rowcount


def command(path, segments, progress, output):
    parts, inputs = [], []
    for i,(a,b) in enumerate(segments):
        parts.extend([f"[0:v]trim=start={a}:end={b},setpts=PTS-STARTPTS[v{i}]",
                      f"[0:a]atrim=start={a}:end={b},asetpts=PTS-STARTPTS[a{i}]"])
        inputs.append(f"[v{i}][a{i}]")
    parts.append("".join(inputs)+f"concat=n={len(inputs)}:v=1:a=1[video][audio]")
    parts.append("[video]fps=30,scale=1080:1800:force_original_aspect_ratio=decrease:"
                 "force_divisible_by=2,pad=1080:1800:(ow-iw)/2:(oh-ih)/2:color=black,"
                 "pad=1080:1920:0:0:color=0x102621,setsar=1,"
                 "drawtext=text='@Afernandescorretor':x=54:y=1840:fontsize=34:fontcolor=white[out]")
    return ["ffmpeg","-nostdin","-v","error","-n","-progress",str(progress),
            "-protocol_whitelist","file","-format_whitelist","matroska,webm,mov,mp4,m4a,3gp,3g2,mj2",
            "-threads","2","-i",str(path),"-filter_complex_threads","2","-filter_complex",";".join(parts),
            "-map","[out]","-map","[audio]","-map_metadata","-1","-c:v","libx264","-preset","veryfast",
            "-threads","2","-crf","19","-pix_fmt","yuv420p","-c:a","aac","-movflags","+faststart",str(output)]


def run(db, folder):
    row=claim(db)
    if not row:
        return False
    ident=row["id"]
    attempt=row["attempts"]+1
    payload=json.loads(row["payload"])
    path=Path(payload["path"])
    duration=sum(b-a for a,b in payload["segments"])
    key=(ident,attempt)
    start=time.monotonic()
    try:
        if digest(path)!=payload["hash"]:
            raise ValueError
        with tempfile.TemporaryDirectory(dir=folder) as tmp:
            output=Path(tmp)/"render.mp4"
            progress=Path(tmp)/"progress"
            proc=subprocess.Popen(command(path,payload["segments"],progress,output),
                                  stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            try:
                while proc.poll() is None:
                    if time.monotonic()-start>TIMEOUT:
                        raise TimeoutError
                    lines=progress.read_text().splitlines() if progress.exists() else []
                    pts=[int(x[12:]) for x in lines if x.startswith("out_time_us=") and x[12:].isdigit()]
                    pct=min(99,int(pts[-1]/(duration*10000))) if pts else 0
                    with db:
                        if not db.execute("""UPDATE jobs SET progress=? WHERE id=? AND attempts=?
                                 AND status='running'""",(pct,*key)).rowcount:
                            return True
                    time.sleep(.2)
                if proc.returncode or not output.is_file():
                    raise ValueError
            finally:
                if proc.poll() is None:
                    proc.kill()
                proc.wait()
            actual=float(subprocess.check_output(["ffprobe","-v","error","-show_entries",
                "format=duration","-of","csv=p=0",str(output)],timeout=10))
            if abs(duration-actual)>.15:
                raise ValueError
            with db:
                if db.execute("""UPDATE jobs SET progress=100,status='completed'
                    WHERE id=? AND attempts=? AND status='running'""",key).rowcount:
                    os.link(output,folder/(ident+".mp4"))
    except (OSError,ValueError,subprocess.SubprocessError):
        with db:
            db.execute("""UPDATE jobs SET status=?,error='Verifique a mídia, faixas, duração e codecs.'
                WHERE id=? AND attempts=? AND status='running'""",
                ("retrying" if attempt<2 else "failed",*key))
    return True


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pasta",type=Path)
    parser.add_argument("acao",choices=["adicionar","processar","listar","cancelar"])
    parser.add_argument("--video",type=Path)
    parser.add_argument("--trechos",help="Lista JSON em segundos, na ordem desejada")
    parser.add_argument("--direitos-confirmados",action="store_true")
    parser.add_argument("--id")
    args=parser.parse_args()
    os.umask(0o077)
    db=connect(args.pasta)
    if args.acao=="adicionar":
        if not (args.video and args.trechos and args.direitos_confirmados):
            parser.error("Informe vídeo, trechos e direitos confirmados.")
        print(enqueue(db,args.video,json.loads(args.trechos)))
    if args.acao=="processar":
        while run(db,args.pasta):
            pass
    if args.acao=="cancelar":
        print(cancel(db,args.id))
    for r in db.execute("SELECT id,status,attempts,progress,error FROM jobs"):
        print(dict(r))
