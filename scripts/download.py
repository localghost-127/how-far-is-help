"""Download every public input into data/raw/ and record what was fetched in data/sources.json.

    python scripts/download.py

Files already in data/raw/ are kept (delete one to fetch it again). The flood map is mine and lives in Google Drive,
so it can't be fetched without signing in: copy flood_stage2/sindh_unet_vs_threshold_2022.tif into data/raw/ by hand.
It is only needed to rebuild data/flood_fraction_100m.tif, which is in the repository.
"""
import hashlib
import json
import shutil
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'data' / 'raw'
BBOX = (66.0, 23.0, 71.8, 29.2)  # west, south, east, north: Sindh plus a margin

GB = 'https://www.geoboundaries.org/api/current/gbOpen/PAK/{}/'
MAP_WCS = ('https://data.malariaatlas.org/geoserver/ows?service=WCS&version=2.0.1&request=GetCoverage'
           '&coverageId=Accessibility__202001_Global_Motorized_Travel_Time_to_Healthcare&format=image/geotiff'
           '&subset=Long({0},{2})&subset=Lat({1},{3})').format(*BBOX)

SOURCES = {
    'pakistan-latest.osm.pbf': 'https://download.geofabrik.de/asia/pakistan-latest.osm.pbf',
    'pak_ppp_2020_UNadj_constrained.tif':
        'https://data.worldpop.org/GIS/Population/Global_2000_2020_Constrained/2020/BSGM/PAK/'
        'pak_ppp_2020_UNadj_constrained.tif',
    'PAK_ADM0.geojson': GB.format('ADM0'),
    'PAK_ADM1.geojson': GB.format('ADM1'),
    'PAK_ADM2.geojson': GB.format('ADM2'),
    'map_travel_time_healthcare_2019.tif': MAP_WCS,
}


def open_url(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'download-script/1.0'}), timeout=300)


def get(url, path):
    part = path.with_name(path.name + '.part')
    with open_url(url) as response, open(part, 'wb') as out:
        shutil.copyfileobj(response, out)
        modified = response.headers.get('Last-Modified')
    part.replace(path)
    return modified


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    log_path = ROOT / 'data' / 'sources.json'
    log = json.loads(log_path.read_text()) if log_path.exists() else {}
    for name, url in SOURCES.items():
        path = RAW / name
        if path.exists():
            print('have', name)
            continue
        if name.endswith('.geojson'):  # the API returns metadata that points at the file
            with open_url(url) as response:
                url = json.load(response)['gjDownloadURL']
        print('fetching', name)
        modified = get(url, path)
        log[name] = {'url': url, 'fetched': date.today().isoformat(), 'last_modified': modified,
                     'bytes': path.stat().st_size, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
        log_path.write_text(json.dumps(log, indent=2) + '\n')


if __name__ == '__main__':
    main()
