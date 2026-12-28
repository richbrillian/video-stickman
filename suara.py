"""Buat suara edge-tts dari naskah/*.txt (nama|suara|rate|pitch|teks) ke hasil/<naskah>/.
Tiap baris menjadi mp3 + json waktu kata. File yang sudah ada dilewati."""
import asyncio, glob, json, os
import edge_tts


async def satu(dasar, suara, rate, pitch, teks):
    kata, audio = [], b""
    async for c in edge_tts.Communicate(teks, suara, rate=rate, pitch=pitch, boundary="WordBoundary").stream():
        if c["type"] == "audio":
            audio += c["data"]
        elif c["type"] == "WordBoundary":
            kata.append([c["text"], c["offset"] / 1e7, (c["offset"] + c["duration"]) / 1e7])
    if not audio or not kata:
        raise RuntimeError("suara kosong")
    open(dasar + ".mp3", "wb").write(audio)
    json.dump(kata, open(dasar + ".json", "w"))


async def main():
    gagal = []
    for berkas in sorted(glob.glob("naskah/*.txt")):
        folder = os.path.join("hasil", os.path.splitext(os.path.basename(berkas))[0])
        os.makedirs(folder, exist_ok=True)
        for baris in open(berkas, encoding="utf-8").read().splitlines():
            if not baris.strip():
                continue
            nama, suara, rate, pitch, teks = baris.split("|", 4)
            dasar = os.path.join(folder, nama)
            if os.path.exists(dasar + ".json"):
                continue
            for coba in range(4):
                try:
                    await asyncio.wait_for(satu(dasar, suara, rate, pitch, teks), 30)
                    print("ok", nama)
                    break
                except Exception as e:
                    print("ulang", nama, e)
                    if coba == 3:
                        gagal.append(f"{berkas} {nama}: {e!r}")
                    await asyncio.sleep(4 * (coba + 1))

    os.makedirs("hasil", exist_ok=True)
    open("hasil/log.txt", "w").write("\n".join(gagal) or "semua ok")


asyncio.run(main())
# ulang 1
