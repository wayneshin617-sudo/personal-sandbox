"""효과음을 ffmpeg 합성음으로 만든다. 외부 음원이 없어 저작권 표기가 필요 없다.

    python3 shorts/assets/make_sfx.py
"""
import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
SFX = HERE / "sfx"
SR = 48000

# name: (ffmpeg -f lavfi 입력, 추가 필터, gain_db)
RECIPES = {
    "whoosh": ("anoisesrc=color=pink:d=0.7:a=0.9:r=48000",
               "bandpass=f=900:width_type=h:w=1400,volume=10dB,afade=t=in:d=0.4:curve=exp,afade=t=out:st=0.4:d=0.3", 0),
    "whoosh2": ("anoisesrc=color=white:d=0.45:a=0.7:r=48000",
                "highpass=f=1500,lowpass=f=7000,afade=t=in:d=0.25:curve=exp,afade=t=out:st=0.25:d=0.2", -2),
    "pop": ("aevalsrc='0.9*sin(2*PI*(700*t-2200*t*t))*exp(-28*t)':d=0.16:s=48000", "", 0),
    "pop2": ("aevalsrc='0.9*sin(2*PI*(1100*t-3000*t*t))*exp(-35*t)':d=0.12:s=48000", "", 0),
    "ding": ("aevalsrc='0.5*(sin(2*PI*1568*t)+0.35*sin(2*PI*3136*t)+0.15*sin(2*PI*4704*t))*exp(-4*t)':d=1.2:s=48000", "", -3),
    "ding_correct": ("aevalsrc='0.5*(sin(2*PI*1047*t)*lt(t,0.12)*exp(-10*t)"
                     "+sin(2*PI*1568*t)*gte(t,0.12)*exp(-5*(t-0.12)))':d=0.9:s=48000", "", -3),
    "notification": ("aevalsrc='0.45*(sin(2*PI*880*t)*lt(t,0.1)+sin(2*PI*1320*t)*gte(t,0.1))*exp(-6*t)':d=0.5:s=48000", "", -3),
    "boing": ("aevalsrc='0.7*sin(2*PI*(260*t+6*sin(2*PI*11*t)))*exp(-5*t)':d=0.6:s=48000", "", -2),
    "boom": ("aevalsrc='0.95*sin(2*PI*(85*t-50*t*t))*exp(-4.5*t)':d=1.0:s=48000", "lowpass=f=400", 2),
    "glitch": ("aevalsrc='0.35*sgn(sin(2*PI*(180+400*mod(floor(t*25),3))*t))*mod(floor(t*40),2)':d=0.35:s=48000",
               "lowpass=f=5000", -6),
    "click": ("anoisesrc=color=white:d=0.06:a=0.5:r=48000", "highpass=f=2500,afade=t=out:d=0.06", -4),
    "tada": ("aevalsrc='0.35*(sin(2*PI*523*t)+sin(2*PI*659*t)*gte(t,0.08)+sin(2*PI*784*t)*gte(t,0.16))*exp(-2.5*t)':d=1.2:s=48000", "", -4),
}


def main():
    SFX.mkdir(parents=True, exist_ok=True)
    index = {}
    for name, (src, flt, gain) in RECIPES.items():
        out = SFX / f"{name}.wav"
        cmd = ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", src]
        if flt:
            cmd += ["-af", flt]
        cmd += ["-ac", "1", "-ar", str(SR), "-c:a", "pcm_s16le", str(out)]
        subprocess.run(cmd, check=True)
        index[name] = {"file": f"sfx/{name}.wav", "gain_db": gain, "lead_silence": 0.0,
                       "license": "자체 합성 (ffmpeg)", "source": "shorts/assets/make_sfx.py"}
    (HERE / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(index)} sfx -> {SFX}")


if __name__ == "__main__":
    main()
