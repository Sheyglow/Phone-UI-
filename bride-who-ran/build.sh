#!/usr/bin/env bash
# Builds the vertical (1080x1920) videos for "Letters from the Bride Who Ran".
#   ./build.sh trailer   -> out/trailer.mp4        (title card + Thin Ice clip + end card)
#   ./build.sh letter N "letter text file"  -> out/letter_N.mp4  (Blue Hour clip + letter text)
# Source clips are expected in clips/thin_ice.mp4 and clips/blue_hour.mp4.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p out tmp

BOLD=/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf
ITAL=/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf
GOLD=0xE8C98A

# Any input shape -> 1080x1920 at 30 fps. Vertical clips are scaled to fill;
# wider clips sit on a blurred copy of themselves instead of being cropped hard.
fit_vertical() {
  local in=$1 out=$2
  ffmpeg -loglevel error -y -i "$in" -filter_complex "\
[0:v]split[a][b];\
[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,gblur=sigma=40,eq=brightness=-0.15[bg];\
[b]scale=1080:1920:force_original_aspect_ratio=decrease[fg];\
[bg][fg]overlay=(W-w)/2:(H-h)/2,fps=30,format=yuv420p[v]" \
    -map "[v]" -map 0:a? -c:v libx264 -crf 18 -c:a aac -ar 48000 -ac 2 "$out"
}

# Plum shadows / warm highlights, soft vignette and grain: one look for the whole series.
GRADE="colorbalance=rs=0.04:bs=0.06:rh=0.04:bh=-0.03,eq=saturation=1.08:contrast=1.04,vignette=PI/5,noise=alls=4:allf=t"

caption() { # text start end y size
  printf '%s' "$1" > "tmp/cap_$2.txt"
  echo "drawtext=fontfile=$ITAL:textfile=tmp/cap_$2.txt:fontsize=${5:-64}:fontcolor=white:borderw=3:bordercolor=black@0.55:x=(w-tw)/2:y=${4:-1450}:alpha='if(lt(t,$2),0,if(lt(t,$2+0.4),(t-$2)/0.4,if(lt(t,$3-0.4),1,if(lt(t,$3),($3-t)/0.4,0))))'"
}

case "${1:-}" in
trailer)
  fit_vertical clips/thin_ice.mp4 tmp/thin_fit.mp4
  D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 tmp/thin_fit.mp4)
  C1=$(caption "She ran from her own wedding…" 0.5 5.5)
  C2=$(caption "…but something was chasing her." 6.5 11)
  C3=$(caption "Now she's writing letters." 12 "$D")
  ffmpeg -loglevel error -y -i tmp/thin_fit.mp4 -vf "$GRADE,$C1,$C2,$C3" \
    -c:v libx264 -crf 18 -c:a aac -ar 48000 -ac 2 tmp/thin_txt.mp4
  # End card for the series launch.
  printf 'LETTERS FROM' > tmp/e1.txt; printf 'THE BRIDE WHO RAN' > tmp/e2.txt
  printf 'Letter 1 · coming soon' > tmp/e3.txt; printf 'Follow so you don’t miss it' > tmp/e4.txt
  ffmpeg -loglevel error -y -f lavfi -i "gradients=s=1080x1920:c0=0x1a0626:c1=0x05010a:x0=540:y0=700:x1=540:y1=1920:d=3.5:r=30" \
    -f lavfi -i anullsrc=r=48000:cl=stereo -t 3.5 -vf "noise=alls=6:allf=t,vignette=PI/4,fade=t=in:d=0.3,\
drawtext=fontfile=$ITAL:textfile=tmp/e1.txt:fontsize=56:fontcolor=$GOLD:x=(w-tw)/2:y=800:alpha='min(1,t/0.4)',\
drawtext=fontfile=$BOLD:textfile=tmp/e2.txt:fontsize=84:fontcolor=white:borderw=2:bordercolor=0xC9A24A@0.6:x=(w-tw)/2:y=880:alpha='min(1,t/0.5)',\
drawtext=fontfile=$ITAL:textfile=tmp/e3.txt:fontsize=56:fontcolor=$GOLD:x=(w-tw)/2:y=1040:alpha='if(lt(t,0.8),0,min(1,(t-0.8)/0.4))',\
drawtext=fontfile=$ITAL:textfile=tmp/e4.txt:fontsize=44:fontcolor=white@0.8:x=(w-tw)/2:y=1130:alpha='if(lt(t,1.2),0,min(1,(t-1.2)/0.4))'" \
    -c:v libx264 -pix_fmt yuv420p -c:a aac -shortest tmp/endcard_series.mp4
  ffmpeg -loglevel error -y -i title_card.mp4 -i tmp/thin_txt.mp4 -i tmp/endcard_series.mp4 -filter_complex \
    "[0:v]fps=30,format=yuv420p,setsar=1[v0];[1:v]setsar=1[v1];[2:v]fps=30,format=yuv420p,setsar=1[v2];\
[0:a]aformat=sample_rates=48000:channel_layouts=stereo[a0];[1:a]aformat=sample_rates=48000:channel_layouts=stereo[a1];[2:a]aformat=sample_rates=48000:channel_layouts=stereo[a2];\
[v0][a0][v1][a1][v2][a2]concat=n=3:v=1:a=1[v][a]" -map "[v]" -map "[a]" \
    -c:v libx264 -crf 18 -c:a aac -b:a 192k -movflags +faststart out/trailer.mp4
  echo out/trailer.mp4 ;;
letter)
  N=$2; TXT=$3
  fit_vertical clips/blue_hour.mp4 tmp/blue_fit.mp4
  printf 'Letter %s' "$N" > tmp/lh.txt
  fold -s -w 30 "$TXT" > tmp/lbody.txt
  ffmpeg -loglevel error -y -i tmp/blue_fit.mp4 -vf "$GRADE,\
drawbox=x=0:y=ih*0.52:w=iw:h=ih*0.48:color=black@0.45:t=fill,\
drawtext=fontfile=$BOLD:textfile=tmp/lh.txt:fontsize=72:fontcolor=$GOLD:x=(w-tw)/2:y=1060:alpha='min(1,t/0.6)',\
drawtext=fontfile=$ITAL:textfile=tmp/lbody.txt:fontsize=54:line_spacing=18:fontcolor=white:x=(w-tw)/2:y=1170:alpha='if(lt(t,1),0,min(1,(t-1)/0.8))'" \
    -c:v libx264 -crf 18 -c:a aac -ar 48000 -ac 2 -movflags +faststart "out/letter_$N.mp4"
  echo "out/letter_$N.mp4" ;;
*) echo "usage: $0 trailer | letter N textfile"; exit 1 ;;
esac
