"""Prova sem dados reais. Requer FFmpeg com libx264, AAC e drawtext."""
from pathlib import Path
import json
import shutil
import subprocess
import tempfile
import fila_video as fila

with tempfile.TemporaryDirectory() as tmp:
    pasta=Path(tmp)
    video=pasta/"ensaio.webm"
    subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i","testsrc2=size=1080x1800:rate=30",
        "-f","lavfi","-i","anoisesrc=color=pink:amplitude=0.02:seed=8","-t","4",
        "-c:v","libvpx","-threads","2","-deadline","realtime","-b:v","6M","-c:a","libopus",video],check=True)
    db=fila.connect(pasta)
    segmentos=[[2,4],[0,1.5]]
    ident=fila.enqueue(db,video,segmentos)
    assert fila.enqueue(db,video,segmentos)==ident
    assert fila.cancel(db,fila.enqueue(db,video,[[0,1]]))==1
    assert fila.claim(db)["id"]==ident and fila.claim(db) is None
    with db:
        db.execute("UPDATE jobs SET started=0 WHERE id=?",(ident,))
    db.close()
    db=fila.connect(pasta)
    assert fila.run(db,pasta)
    row=db.execute("SELECT status,attempts,progress FROM jobs WHERE id=?",(ident,)).fetchone()
    assert tuple(row)==("completed",2,100),tuple(row)
    assert not fila.run(db,pasta)
    saida=pasta/(ident+".mp4")
    probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_entries",
        "stream=codec_name,codec_type,nb_frames,width,height,avg_frame_rate,duration:packet=stream_index,dts_time",
        "-of","json",saida]))
    for i,s in enumerate(probe["streams"]):
        pts=[float(p["dts_time"]) for p in probe["packets"] if p["stream_index"]==i]
        assert pts and all(b>a for a,b in zip(pts,pts[1:]))
    v,a=probe["streams"]
    assert (v["width"],v["height"],v["avg_frame_rate"],v["codec_name"],a["codec_name"])==(1080,1920,"30/1","h264","aac")
    assert int(v["nb_frames"])==105 and abs(float(a["duration"])-3.5)<.08
    subprocess.run(["ffmpeg","-v","error","-xerror","-i",saida,"-f","null","-"],check=True)
    dest=Path("evidencias/r16")
    (dest/"fila.json").write_text(json.dumps(dict(fila=dict(row),streams=probe["streams"],dts="OK"),indent=2)+"\n")
    shutil.copyfile(saida,dest/"ensaio30.mp4")
    print("Fila retomada após interrupção, 105 quadros, AAC e DTS OK")
