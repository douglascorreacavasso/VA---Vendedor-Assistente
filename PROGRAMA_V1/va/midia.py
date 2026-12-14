# -*- coding: utf-8 -*-
"""Fotos e vídeos dos produtos: guarda as fotos (já recortadas na tela), e faz o MINI VÍDEO (mp4) e o GIF
passando pelas fotos com zoom suave, usando o ffmpeg que já está no PC. Escrito pelo Claude em 02/12/2026."""
import base64
import glob
import os
import re
import shutil
import subprocess
import time

EXT = {'image/jpeg': '.jpg', 'image/png': '.png', 'image/webp': '.webp', 'video/mp4': '.mp4', 'video/webm': '.webm',
       'video/quicktime': '.mov', 'image/gif': '.gif'}


def achar_ffmpeg():
    f = shutil.which('ffmpeg')
    if f:
        return f
    base = os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Microsoft', 'WinGet', 'Packages')
    for c in glob.glob(os.path.join(base, 'Gyan.FFmpeg*', '**', 'ffmpeg.exe'), recursive=True):
        return c
    return None


def salvar_arquivo(pasta_fotos, produto_ref, data_url, nome=''):
    m = re.match(r'^data:([\w/+.-]+);base64,(.*)$', data_url or '', re.S)
    if not m:
        raise ValueError('arquivo inválido')
    tipo, b64 = m.group(1), m.group(2)
    if tipo not in EXT:
        raise ValueError('tipo de arquivo não aceito: ' + tipo)
    dados = base64.b64decode(b64)
    if len(dados) > 60 * 1024 * 1024:
        raise ValueError('arquivo grande demais (60 MB)')
    ref = re.sub(r'[^A-Za-z0-9_]', '', str(produto_ref))[:30] or 'novo'
    pasta = os.path.join(pasta_fotos, ref)
    os.makedirs(pasta, exist_ok=True)
    base = re.sub(r'[^A-Za-z0-9_\-]', '_', os.path.splitext(nome or 'arquivo')[0])[:40] or 'arquivo'
    arq = f'{time.strftime("%Y%m%d_%H%M%S")}_{int(time.time() * 1000) % 1000:03d}_{base}{EXT[tipo]}'
    with open(os.path.join(pasta, arq), 'wb') as f:
        f.write(dados)
    return f'{ref}/{arq}'


def mini_video(pasta_fotos, fotos_rel, saida_rel_ref, segundos_por_foto=1.6, legenda=''):
    """slideshow com zoom suave (1080×1080) em mp4 + gif leve (480 px)."""
    ff = achar_ffmpeg()
    if not ff:
        raise RuntimeError('ffmpeg não encontrado no PC')
    fotos = [os.path.join(pasta_fotos, f) for f in fotos_rel if f and os.path.isfile(os.path.join(pasta_fotos, f))
             and os.path.splitext(f)[1].lower() in ('.jpg', '.jpeg', '.png', '.webp')][:9]
    if not fotos:
        raise ValueError('precisa de pelo menos 1 foto salva')
    ref = re.sub(r'[^A-Za-z0-9_]', '', str(saida_rel_ref))[:30] or 'novo'
    pasta = os.path.join(pasta_fotos, ref)
    os.makedirs(pasta, exist_ok=True)
    carimbo = time.strftime('%Y%m%d_%H%M%S')
    mp4 = os.path.join(pasta, f'{carimbo}_mini_video.mp4')
    gif = os.path.join(pasta, f'{carimbo}_mini.gif')
    fps = 25
    n = max(1, int(segundos_por_foto * fps))
    ent, filtros = [], []
    for i, f in enumerate(fotos):
        ent += ['-loop', '1', '-t', f'{segundos_por_foto}', '-i', f]
        zoom = "min(zoom+0.0018,1.12)" if i % 2 == 0 else "if(eq(on,1),1.12,max(zoom-0.0018,1.0))"
        filtros.append(f'[{i}:v]scale=1400:1400:force_original_aspect_ratio=decrease,pad=1400:1400:(ow-iw)/2:(oh-ih)/2:color=white,'
                       f"zoompan=z='{zoom}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n}:s=1080x1080:fps={fps},setsar=1[v{i}]")
    junta = ''.join(f'[v{i}]' for i in range(len(fotos))) + f'concat=n={len(fotos)}:v=1:a=0,format=yuv420p[saida]'
    cmd = [ff, '-y', *ent, '-filter_complex', ';'.join(filtros) + ';' + junta, '-map', '[saida]', '-c:v', 'libx264',
           '-preset', 'veryfast', '-crf', '23', '-movflags', '+faststart', mp4]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=240, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    if r.returncode != 0 or not os.path.exists(mp4):
        raise RuntimeError('ffmpeg falhou: ' + (r.stderr or '')[-400:])
    r2 = subprocess.run([ff, '-y', '-i', mp4, '-vf', 'fps=10,scale=480:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse',
                         gif], capture_output=True, text=True, timeout=180, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    return {'video': f'{ref}/{os.path.basename(mp4)}', 'gif': f'{ref}/{os.path.basename(gif)}' if r2.returncode == 0 else '',
            'segundos': round(len(fotos) * segundos_por_foto, 1)}


def converter_video(pasta_fotos, rel):
    """vídeo do celular (.mov/.webm) vira .mp4 (formato que a Shopee aceita)."""
    ff = achar_ffmpeg()
    ent = os.path.join(pasta_fotos, rel)
    if not ff or not os.path.isfile(ent) or ent.lower().endswith('.mp4'):
        return rel
    sai = os.path.splitext(ent)[0] + '.mp4'
    r = subprocess.run([ff, '-y', '-i', ent, '-t', '60', '-vf', "scale='min(1280,iw)':-2", '-c:v', 'libx264', '-preset', 'veryfast',
                        '-crf', '24', '-c:a', 'aac', '-movflags', '+faststart', sai], capture_output=True, text=True, timeout=300,
                       creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    return os.path.relpath(sai, pasta_fotos).replace('\\', '/') if r.returncode == 0 else rel
