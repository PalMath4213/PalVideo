"""Copia mpv e le librerie che non si trovano di solito su un sistema. Gira nel contenitore."""
import os
import re
import shutil
import subprocess
import sys

DEL_SISTEMA = re.compile(r"(ld-linux|libc|libm|libdl|librt|libpthread|libresolv|libgcc_s|libstdc\+\+|libEGL|libGL|libGLX|"
                         r"libGLdispatch|libX11|libX11-xcb|libxcb[^.]*|libXext|libXau|libXdmcp|libdrm|libva[^.]*|libpulse[^.]*|"
                         r"libdbus-1|libsystemd)(-x86-64)?\.so")
destinazione, riserva, kerberos = sys.argv[1:]
for c in (destinazione, riserva, kerberos):
    os.makedirs(c)
percorsi = dict(re.findall(r"^\s*(\S+) \(libc6,x86-64[^)]*\) => (\S+)", subprocess.check_output(["ldconfig", "-p"], text=True), re.M))


def servono(f):
    return re.findall(r"NEEDED.*\[(.+)\]", subprocess.check_output(["readelf", "-d", f], text=True))


shutil.copy("/usr/local/bin/mpv", destinazione)
coda, visti = servono("/usr/local/bin/mpv"), set()
while coda:
    n = coda.pop()
    if n in visti:
        continue
    visti.add(n)
    if re.match(r"libva", n):
        shutil.copy(percorsi[n], os.path.join(riserva, n))
    if DEL_SISTEMA.match(n):
        continue
    f = os.path.join(destinazione, n)
    shutil.copy(percorsi[n], f)
    coda += servono(f)
# Qt vuole Kerberos anche se non lo si usa, e il runtime di Flatpak non ce l'ha.
coda = ["libgssapi_krb5.so.2"]
while coda:
    n = coda.pop()
    f = os.path.join(kerberos, n)
    if not DEL_SISTEMA.match(n) and not os.path.exists(f):
        shutil.copy(percorsi[n], f)
        coda += servono(f)
for f in [os.path.join(c, n) for c in (destinazione, kerberos) for n in os.listdir(c)]:
    subprocess.run(["strip", "--strip-unneeded", f], check=True)
    subprocess.run(["patchelf", "--set-rpath", "$ORIGIN", f], check=True)
print("dal sistema:", *sorted(x for x in visti if DEL_SISTEMA.match(x)))
print("nel pacchetto:", *sorted(os.listdir(destinazione)))
