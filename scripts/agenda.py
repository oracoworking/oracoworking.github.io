"""Lê a agenda pública (livre/ocupado) do ORA e gera data/agenda.json só com os horários ocupados."""
import json, re, urllib.request, datetime as dt, os, sys
from zoneinfo import ZoneInfo
TZ = ZoneInfo('America/Sao_Paulo')
URL = os.environ.get('AGENDA_ICS', 'https://calendar.google.com/calendar/ical/coworking.ora%40gmail.com/public/basic.ics')
OUT = os.path.join(os.path.dirname(__file__), '..', 'data', 'agenda.json')

def parse_dt(val, params):
    if 'VALUE=DATE' in params:
        d = dt.datetime.strptime(val[:8], '%Y%m%d'); return d.replace(tzinfo=TZ), True
    if val.endswith('Z'):
        return dt.datetime.strptime(val, '%Y%m%dT%H%M%SZ').replace(tzinfo=dt.timezone.utc).astimezone(TZ), False
    m = re.search(r'TZID=([^;:]+)', params)
    z = ZoneInfo(m.group(1)) if m else TZ
    return dt.datetime.strptime(val[:15], '%Y%m%dT%H%M%S').replace(tzinfo=z).astimezone(TZ), False

def main():
    try:
        raw = urllib.request.urlopen(URL, timeout=30).read().decode('utf-8')
    except Exception as e:
        print('falha ao ler a agenda:', e); sys.exit(0)  # mantém o arquivo anterior
    raw = re.sub(r'\r?\n[ \t]', '', raw)
    now = dt.datetime.now(TZ); end = now + dt.timedelta(days=45)
    busy = []
    for ev in raw.split('BEGIN:VEVENT')[1:]:
        ev = ev.split('END:VEVENT')[0]
        if re.search(r'^TRANSP:TRANSPARENT', ev, re.M) or re.search(r'^STATUS:CANCELLED', ev, re.M):
            continue
        f = {}
        for line in ev.splitlines():
            if ':' not in line: continue
            k, v = line.split(':', 1); name = k.split(';')[0]; f[name] = (k, v.strip())
        if 'DTSTART' not in f: continue
        s, allday = parse_dt(f['DTSTART'][1], f['DTSTART'][0])
        e = parse_dt(f['DTEND'][1], f['DTEND'][0])[0] if 'DTEND' in f else s + dt.timedelta(days=1 if allday else 0, hours=0 if allday else 1)
        if e < now or s > end: continue
        busy.append([s.isoformat(timespec='minutes'), e.isoformat(timespec='minutes')])
    busy.sort()
    data = {'atualizado': now.isoformat(timespec='minutes'), 'abre': 8, 'fecha': 22, 'ocupado': busy}
    old = None
    if os.path.exists(OUT):
        old = json.load(open(OUT))
    if old and old.get('ocupado') == busy:
        print('sem mudanças'); return
    json.dump(data, open(OUT, 'w'), ensure_ascii=False, indent=1)
    print('atualizado:', len(busy), 'blocos ocupados')

if __name__ == '__main__':
    main()
