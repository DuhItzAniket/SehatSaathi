"""Check the pinned approximate-area dataset; this is not an official boundary audit."""
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKET = 'data/regions/karnataka-boundary.json'
RECORD = 'data/regions/provenance.json'


def digest(value):
    return sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def validate(packet, record):
    if record['packet'] != PACKET or digest(packet) != record['packet_digest']:
        raise ValueError('boundary_binding_changed')
    if set(packet) != {'regionId', 'geometry'} or packet['regionId'] != 'IN-KA':
        raise ValueError('unsupported_region_packet')
    if (record['boundary_id'] != 'IND-ADM1-1811400' or record['feature_properties']['shapeISO'] != 'IN-KA'
            or record['feature_properties']['shapeID'] != '1811400B56841107211215'
            or record['download_url'] != 'https://github.com/wmgeolab/geoBoundaries/raw/9469f09/releaseData/gbOpen/IND/ADM1/geoBoundaries-IND-ADM1_simplified.geojson'
            or record['source_sha256'] != '4c63fe43294a391e8f2de4e9f86f3edb60f8688275b9fee90c61fb2aa0c26061'):
        raise ValueError('boundary_source_review_changed')
    if (record['original_license_url'] != 'https://creativecommons.org/licenses/by/2.5/in/'
            or record['geoboundaries_license_url'] != 'https://creativecommons.org/licenses/by/4.0/'
            or record['source_project_url'] != 'https://github.com/datameet/maps'
            or record['border_margin_metres'] != 5000 or record['maximum_accuracy_metres'] != 10000):
        raise ValueError('boundary_use_review_changed')
    geometry = packet['geometry']
    if set(geometry) != {'type', 'coordinates'} or geometry['type'] != 'Polygon' or not geometry['coordinates']:
        raise ValueError('invalid_geometry')
    for ring in geometry['coordinates']:
        if not 4 <= len(ring) <= 10000 or ring[0] != ring[-1]:
            raise ValueError('invalid_ring')
        for point in ring:
            if (len(point) != 2 or any(type(n) not in (int, float) or not isfinite(n) for n in point)
                    or abs(point[0]) > 180 or abs(point[1]) > 90):
                raise ValueError('invalid_point')


if __name__ == '__main__':
    validate(json.loads((ROOT/PACKET).read_text(encoding='utf-8')), json.loads((ROOT/RECORD).read_text(encoding='utf-8')))
    print('Pinned Karnataka approximate-area geometry, attribution and use limits verified. Official/current boundary accuracy is not established.')
