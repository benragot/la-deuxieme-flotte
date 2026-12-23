# colonnes : centre de chaque case
w=$1; X=$2; Y=$3
p(){ echo $((X + 50 + ($1 % 10) * 70)) $((Y + 80 + ($1 / 10) * 100)); }
for n in 0 1 2 3 4 5 6 7 10 11 12 13 14 15; do
  set -- $(p $n); xdotool mousemove $1 $2 sleep 0.2 mousemove $(($1+1)) $2 sleep 0.2 mousedown 1 sleep 0.08 mouseup 1 sleep 0.2
done
set -- $(p 8); xdotool mousemove $1 $2 sleep 0.3 key a sleep 0.4 click 1 sleep 0.3
set -- $(p 9); xdotool mousemove $1 $2 sleep 0.3 key b sleep 0.4 mousemove $(($1+1)) $2 sleep 0.2 click 1 sleep 0.3
