#!/usr/bin/env python3
"""
This script analyzes location data from FORMIS publications and creates a world map heatmap.
It should be run from the Scripts/ folder.
"""
import os
import json
import re
import unicodedata
import difflib
from collections import Counter
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Polygon
import geopandas as gpd

def load_json_data(file_path):
    with open(file_path, 'r', encoding='utf-8') as f:
        return json.load(f)

def get_country_coordinates():
    # A comprehensive list of country coordinates
    return {
        "Afghanistan": (33.93911, 67.709953), "Albania": (41.153332, 20.168331),
        "Algeria": (28.033886, 1.659626), "Andorra": (42.546245, 1.601554),
        "Angola": (-11.202692, 17.873887), "Argentina": (-38.416097, -63.616672),
        "Armenia": (40.069099, 45.038189), "Australia": (-25.274398, 133.775136),
        "Austria": (47.516231, 14.550072), "Azerbaijan": (40.143105, 47.576927),
        "Bahrain": (25.930414, 50.637772), "Bangladesh": (23.684994, 90.356331),
        "Belarus": (53.709807, 27.953389), "Belgium": (50.503887, 4.469936),
        "Bhutan": (27.514162, 90.433601), "Bolivia": (-16.290154, -63.588653),
        "Bosnia and Herzegovina": (43.915886, 17.679076), "Botswana": (-22.328474, 24.684866),
        "Brazil": (-14.235004, -51.92528), "Brunei": (4.535277, 114.727669),
        "Bulgaria": (42.733883, 25.48583), "Burkina Faso": (12.238333, -1.561593),
        "Burundi": (-3.373056, 29.918886), "Cambodia": (12.565679, 104.990963),
        "Cameroon": (7.369722, 12.354722), "Canada": (56.130366, -106.346771),
        "Central African Republic": (6.611111, 20.939444), "Chad": (15.454166, 18.732207),
        "Chile": (-35.675147, -71.542969), "China": (35.86166, 104.195397),
        "Colombia": (4.570868, -74.297333), "Congo": (-0.228021, 15.827659),
        "Costa Rica": (9.748917, -83.753428), "Croatia": (45.1, 15.2),
        "Cuba": (21.521757, -77.781167), "Cyprus": (35.126413, 33.429859),
        "Czech Republic": (49.817492, 15.472962), "Denmark": (56.26392, 9.501785),
        "Djibouti": (11.825138, 42.590275), "Dominican Republic": (18.735693, -70.162651),
        "Ecuador": (-1.831239, -78.183406), "Egypt": (26.820553, 30.802498),
        "El Salvador": (13.794185, -88.89653), "Equatorial Guinea": (1.650801, 10.267895),
        "Eritrea": (15.179384, 39.782334), "Estonia": (58.595272, 25.013607),
        "Ethiopia": (9.145, 40.489673), "Fiji": (-16.578193, 179.414413),
        "Finland": (61.92411, 25.748151), "France": (46.227638, 2.213749),
        "Gabon": (-0.803689, 11.609444), "Georgia": (42.315407, 43.356892),
        "Germany": (51.165691, 10.451526), "Ghana": (7.946527, -1.023194),
        "Greece": (39.074208, 21.824312), "Guatemala": (15.783471, -90.230759),
        "Guinea": (9.945587, -9.696645), "Haiti": (18.971187, -72.285215),
        "Honduras": (15.199999, -86.241905), "Hungary": (47.162494, 19.503304),
        "Iceland": (64.963051, -19.020835), "India": (20.593684, 78.96288),
        "Indonesia": (-0.789275, 113.921327), "Iran": (32.427908, 53.688046),
        "Iraq": (33.223191, 43.679291), "Ireland": (53.41291, -8.24389),
        "Israel": (31.046051, 34.851612), "Italy": (41.87194, 12.56738),
        "Jamaica": (18.109581, -77.297508), "Japan": (36.204824, 138.252924),
        "Jordan": (30.585164, 36.238414), "Kazakhstan": (48.019573, 66.923684),
        "Kenya": (-0.023559, 37.906193), "Kuwait": (29.31166, 47.481766),
        "Kyrgyzstan": (41.20438, 74.766098), "Laos": (19.85627, 102.495496),
        "Latvia": (56.879635, 24.603189), "Lebanon": (33.854721, 35.862285),
        "Lesotho": (-29.609988, 28.233608), "Liberia": (6.428055, -9.429499),
        "Libya": (26.3351, 17.228331), "Liechtenstein": (47.166, 9.555373),
        "Lithuania": (55.169438, 23.881275), "Luxembourg": (49.815273, 6.129583),
        "Madagascar": (-18.766947, 46.869107), "Malawi": (-13.254308, 34.301525),
        "Malaysia": (4.210484, 101.975766), "Maldives": (3.202778, 73.22068),
        "Mali": (17.570692, -3.996166), "Malta": (35.937496, 14.375416),
        "Mauritania": (21.00789, -10.940835), "Mauritius": (-20.348404, 57.552152),
        "Mexico": (23.634501, -102.552784), "Moldova": (47.411631, 28.369885),
        "Monaco": (43.750298, 7.412841), "Mongolia": (46.862496, 103.846656),
        "Montenegro": (42.708678, 19.37439), "Morocco": (31.791702, -7.09262),
        "Mozambique": (-18.665695, 35.529562), "Myanmar": (21.913965, 95.956223),
        "Namibia": (-22.95764, 18.49041), "Nepal": (28.394857, 84.124008),
        "Netherlands": (52.132633, 5.291266), "New Zealand": (-40.900557, 174.885971),
        "Nicaragua": (12.865416, -85.207229), "Niger": (17.607789, 8.081666),
        "Nigeria": (9.081999, 8.675277), "North Korea": (40.339852, 127.510093),
        "North Macedonia": (41.608635, 21.745275), "Norway": (60.472024, 8.468946),
        "Oman": (21.512583, 55.923255), "Pakistan": (30.375321, 69.345116),
        "Palestine": (31.952162, 35.233154), "Panama": (8.537981, -80.782127),
        "Papua New Guinea": (-6.314993, 143.95555), "Paraguay": (-23.442503, -58.443832),
        "Peru": (-9.189967, -75.015152), "Philippines": (12.879721, 121.774017),
        "Poland": (51.919438, 19.145136), "Portugal": (39.399872, -8.224454),
        "Qatar": (25.354826, 51.183884), "Romania": (45.943161, 24.96676),
        "Russia": (61.52401, 105.318756), "Rwanda": (-1.940278, 29.873888),
        "Saudi Arabia": (23.885942, 45.079162), "Senegal": (14.497401, -14.452362),
        "Serbia": (44.016521, 21.005859), "Sierra Leone": (8.460555, -11.779889),
        "Singapore": (1.352083, 103.819836), "Slovakia": (48.669026, 19.699024),
        "Slovenia": (46.151241, 14.995463), "Somalia": (5.152149, 46.199616),
        "South Africa": (-30.559482, 22.937506), "South Korea": (35.907757, 127.766922),
        "South Sudan": (6.876991, 31.306978), "Spain": (40.463667, -3.74922),
        "Sri Lanka": (7.873054, 80.771797), "Sudan": (12.862807, 30.217636),
        "Suriname": (3.919305, -56.027783), "Sweden": (60.128161, 18.643501),
        "Switzerland": (46.818188, 8.227512), "Syria": (34.802075, 38.996815),
        "Taiwan": (23.69781, 120.960515), "Tajikistan": (38.861034, 71.276093),
        "Tanzania": (-6.369028, 34.888822), "Thailand": (15.870032, 100.992541),
        "Togo": (8.619543, 0.824782), "Tunisia": (33.886917, 9.537499),
        "Turkey": (38.963745, 35.243322), "Turkmenistan": (38.969719, 59.556278),
        "Uganda": (1.373333, 32.290275), "Ukraine": (48.379433, 31.16558),
        "United Arab Emirates": (23.424076, 53.847818), "United Kingdom": (55.378051, -3.435973),
        "United States": (37.09024, -95.712891), "Uruguay": (-32.522779, -55.765835),
        "Uzbekistan": (41.377491, 64.585262), "Vatican City": (41.902916, 12.453389),
        "Venezuela": (6.42375, -66.58973), "Vietnam": (14.058324, 108.277199),
        "Yemen": (15.552727, 48.516388), "Zambia": (-13.133897, 27.849332),
        "Zimbabwe": (-19.015438, 29.154857)
    }

COUNTRY_ALIASES = {
    'usa': 'united states', 'u s a': 'united states', 'us': 'united states',
    'united states of america': 'united states', 'united states': 'united states',
    'uk': 'united kingdom', 'u k': 'united kingdom', 'england': 'united kingdom',
    'scotland': 'united kingdom', 'wales': 'united kingdom',
    'northern ireland': 'united kingdom', 'great britain': 'united kingdom',
    'britain': 'united kingdom',
    'brasil': 'brazil',
    'deutschland': 'germany',
    'espana': 'spain',
    'italia': 'italy',
    'mexico': 'mexico', 'méxico': 'mexico',
    'russian federation': 'russia',
    'czech republic': 'czechia',
    'turkey': 'turkiye',
    'republic of korea': 'south korea', 'korea': 'south korea',
    'dem rep congo': 'dem rep congo',
    'democratic republic of the congo': 'dem rep congo',
    'ivory coast': 'cote d ivoire',
    'holland': 'netherlands',
    'uae': 'united arab emirates',
    'vatican': 'vatican city',
}

CITY_TO_COUNTRY = {
    'paris': 'france', 'new york': 'united states', 'london': 'united kingdom',
    'oxford': 'united kingdom', 'cambridge': 'united kingdom',
    'moscow': 'russia', 'st petersburg': 'russia', 'munich': 'germany',
    'munchen': 'germany', 'mnchen': 'germany', 'm nchen': 'germany', 'berlin': 'germany',
    'leipzig': 'germany', 'stuttgart': 'germany', 'heidelberg': 'germany',
    'sao paulo': 'brazil', 's o paulo': 'brazil', 'piracicaba': 'brazil',
    'ilheus': 'brazil', 'new delhi': 'india', 'boulder': 'united states',
    'boston': 'united states', 'tokyo': 'japan', 'leiden': 'netherlands',
    'wageningen': 'netherlands', 'dordrecht': 'netherlands',
    'amsterdam': 'netherlands', 'basel': 'switzerland', 'cham': 'switzerland',
    'bogota': 'colombia', 'bogot': 'colombia', 'chicago': 'united states',
    'leuven': 'belgium', 'adelaide': 'australia', 'sydney': 'australia',
    'melbourne': 'australia', 'vienna': 'austria', 'madrid': 'spain',
    'barcelona': 'spain', 'rome': 'italy', 'zurich': 'switzerland',
    'geneva': 'switzerland', 'beijing': 'china', 'shanghai': 'china',
    'seoul': 'south korea', 'bangkok': 'thailand', 'nairobi': 'kenya',
    'pretoria': 'south africa', 'cape town': 'south africa',
    'toronto': 'canada', 'vancouver': 'canada', 'montreal': 'canada',
    'mexico city': 'mexico', 'buenos aires': 'argentina',
    'santiago': 'chile', 'lima': 'peru', 'madison': 'united states',
    'austin': 'united states', 'gainesville': 'united states',
    'davis': 'united states', 'ithaca': 'united states',
    'berkeley': 'united states', 'los angeles': 'united states',
    'san francisco': 'united states', 'seattle': 'united states',
    'atlanta': 'united states', 'urbana': 'united states',
    'champaign': 'united states', 'college station': 'united states',
    'state college': 'united states', 'lawrence': 'united states',
    'philadelphia': 'united states', 'recife': 'brazil',
    'rio de janeiro': 'brazil', 'belo horizonte': 'brazil',
    'campinas': 'brazil', 'curitiba': 'brazil', 'porto alegre': 'brazil',
    'manaus': 'brazil', 'brasilia': 'brazil', 'vicosa': 'brazil',
    'jena': 'germany', 'graz': 'austria', 'sofia': 'bulgaria',
    'frankfurt': 'germany', 'hamburg': 'germany', 'cologne': 'germany',
    'bonn': 'germany', 'freiburg': 'germany', 'wurzburg': 'germany',
    'regensburg': 'germany', 'mainz': 'germany', 'dresden': 'germany',
    'kiel': 'germany', 'konstanz': 'germany', 'erlangen': 'germany',
    'tubingen': 'germany', 'berlin heidelberg': 'germany',
    'lausanne': 'switzerland', 'bern': 'switzerland', 'fribourg': 'switzerland',
    'milan': 'italy', 'florence': 'italy', 'naples': 'italy', 'turin': 'italy',
    'padova': 'italy', 'pisa': 'italy', 'bologna': 'italy',
    'valencia': 'spain', 'seville': 'spain', 'granada': 'spain',
    'porto': 'portugal', 'coimbra': 'portugal', 'lisbon': 'portugal',
    'utrecht': 'netherlands', 'groningen': 'netherlands', 'rotterdam': 'netherlands',
    'nijmegen': 'netherlands', 'ghent': 'belgium', 'antwerp': 'belgium',
    'louvain': 'belgium', 'brussels': 'belgium',
    'lyon': 'france', 'marseille': 'france', 'toulouse': 'france',
    'montpellier': 'france', 'bordeaux': 'france', 'strasbourg': 'france',
    'rennes': 'france', 'orsay': 'france',
    'edinburgh': 'united kingdom', 'glasgow': 'united kingdom',
    'cardiff': 'united kingdom', 'dublin': 'ireland',
    'warsaw': 'poland', 'krakow': 'poland', 'prague': 'czechia',
    'budapest': 'hungary', 'athens': 'greece', 'helsinki': 'finland',
    'oslo': 'norway', 'stockholm': 'sweden', 'uppsala': 'sweden',
    'copenhagen': 'denmark', 'aarhus': 'denmark',
    'kyiv': 'ukraine', 'kiev': 'ukraine', 'minsk': 'belarus',
    'vilnius': 'lithuania', 'riga': 'latvia', 'tallinn': 'estonia',
    'istanbul': 'turkiye', 'ankara': 'turkiye',
    'jerusalem': 'israel', 'tel aviv': 'israel', 'cairo': 'egypt',
    'tehran': 'iran', 'karachi': 'pakistan', 'lahore': 'pakistan',
    'dhaka': 'bangladesh', 'colombo': 'sri lanka', 'kathmandu': 'nepal',
    'hanoi': 'vietnam', 'manila': 'philippines', 'jakarta': 'indonesia',
    'kuala lumpur': 'malaysia', 'taipei': 'taiwan',
    'osaka': 'japan', 'kyoto': 'japan', 'nagoya': 'japan',
    'sapporo': 'japan', 'tsukuba': 'japan',
    'auckland': 'new zealand', 'wellington': 'new zealand',
    'canberra': 'australia', 'brisbane': 'australia', 'perth': 'australia',
    'hobart': 'australia', 'townsville': 'australia',
    'johannesburg': 'south africa', 'durban': 'south africa',
    'stellenbosch': 'south africa', 'accra': 'ghana', 'lagos': 'nigeria',
    'kampala': 'uganda', 'addis ababa': 'ethiopia', 'harare': 'zimbabwe',
    'lusaka': 'zambia', 'maputo': 'mozambique', 'antananarivo': 'madagascar',
    'saskatoon': 'canada', 'edmonton': 'canada', 'ottawa': 'canada',
    'guelph': 'canada', 'halifax': 'canada', 'winnipeg': 'canada',
    'calgary': 'canada', 'puebla': 'mexico', 'monterrey': 'mexico',
    'guadalajara': 'mexico',
    'so paulo': 'brazil', 'viosa': 'brazil', 'bogot d c': 'colombia',
    'genve': 'switzerland', 'nyon': 'switzerland',
    'the hague': 'netherlands', 'novosibirsk': 'russia',
    'warszawa': 'poland', 'wien': 'austria',
}

US_STATE_ABBREVIATIONS = {
    'al', 'ak', 'az', 'ar', 'ca', 'co', 'ct', 'de', 'fl', 'ga', 'hi', 'id',
    'il', 'in', 'ia', 'ks', 'ky', 'la', 'me', 'md', 'ma', 'mi', 'mn', 'ms',
    'mo', 'mt', 'ne', 'nv', 'nh', 'nj', 'nm', 'ny', 'nc', 'nd', 'oh', 'ok',
    'or', 'pa', 'ri', 'sc', 'sd', 'tn', 'tx', 'ut', 'vt', 'va', 'wa', 'wv',
    'wi', 'wy', 'dc', 'd c', 'district of columbia',
}


def _normalize_key(value):
    """Lowercase, strip accents and punctuation for country comparison."""
    value = unicodedata.normalize('NFKD', value).encode('ascii', 'ignore').decode()
    value = re.sub(r'[^a-z0-9 ]+', ' ', value.lower())
    return re.sub(r'\s+', ' ', value).strip()


def _strip_address_noise(part):
    """Remove trailing page counts and bibliographic punctuation from a part."""
    part = part.strip().rstrip('.,;')
    part = re.sub(
        r'\.?\s+(?:[ivxlcdm]+|\d+)(?:\s*\+\s*(?:[ivxlcdm]+|\d+))?\s*p\.?$',
        '', part, flags=re.IGNORECASE,
    )
    part = re.sub(r'^\d+\s*p\.?$', '', part)
    return part.strip().rstrip('.,;')


def normalize_location(location):
    key = _normalize_key(_strip_address_noise(location))
    if key in US_STATE_ABBREVIATIONS:
        return 'united states'
    key = COUNTRY_ALIASES.get(key, key)
    return CITY_TO_COUNTRY.get(key, key)


def _canonical_key(value):
    key = _normalize_key(value)
    return COUNTRY_ALIASES.get(key, key)


def find_best_match(location, known_locations):
    key = normalize_location(location)
    if not key:
        return None
    known = {_canonical_key(name): name for name in known_locations}
    if key in known:
        return known[key]
    matches = difflib.get_close_matches(key, list(known), n=1, cutoff=0.85)
    return known[matches[0]] if matches else None


def resolve_address_country(address, known_locations):
    """Resolve a full ``address`` field to a known country name, if possible."""
    parts = [part.strip() for part in address.split(',') if part.strip()]
    for part in reversed(parts):
        match = find_best_match(part, known_locations)
        if match:
            return match
    return None

def create_abstract_continents():
    continents = {
        'North America': [
            (-170, 75), (-60, 75), (-50, 15), (-130, 15), (-170, 75)
        ],
        'South America': [
            (-80, 15), (-35, 15), (-50, -60), (-80, -60), (-80, 15)
        ],
        'Europe': [
            (-10, 70), (40, 70), (40, 35), (-10, 35), (-10, 70)
        ],
        'Africa': [
            (-20, 35), (50, 35), (50, -35), (-20, -35), (-20, 35)
        ],
        'Asia': [
            (40, 70), (150, 70), (150, 0), (40, 0), (40, 70)
        ],
        'Oceania': [
            (110, 0), (180, 0), (180, -50), (110, -50), (110, 0)
        ],
        'Antarctica': [
            (-180, -60), (180, -60), (180, -90), (-180, -90), (-180, -60)
        ]
    }
    return continents

def aggregate_country_counts(bibtex_records, known_locations):
    """Resolve each address to a canonical country and aggregate the counts."""
    country_counts = Counter()
    unmatched = Counter()
    total_addresses = 0
    for record in bibtex_records:
        address = record.get('address', '').strip()
        if not address:
            continue
        total_addresses += 1
        country = resolve_address_country(address, known_locations)
        if country:
            country_counts[country] += 1
        else:
            unmatched[address.split(',')[-1].strip()] += 1
    return country_counts, unmatched, total_addresses


def create_world_map_heatmap(bibtex_records, output_dir):
    # Resolve every address to a canonical country and aggregate the counts.
    country_coords = get_country_coordinates()
    all_known_locations = list(country_coords.keys())
    country_counts, unmatched, total_addresses = aggregate_country_counts(
        bibtex_records, all_known_locations
    )

    if unmatched:
        top_unmatched = ', '.join(f"{value} ({count})" for value, count in unmatched.most_common(5))
        print(f"Unresolved address suffixes ({len(unmatched)} unique): {top_unmatched}")
    resolved = sum(country_counts.values())
    print(f"Resolved {resolved}/{total_addresses} address records to {len(country_counts)} countries.")
    if not country_counts:
        print("No address records could be resolved; creating an empty heatmap.")

    # Create world map
    plt.figure(figsize=(30, 15), dpi=300)
    ax = plt.gca()
    
    # Create abstract continent shapes
    continents = create_abstract_continents()
    for continent, coords in continents.items():
        poly = Polygon(coords, closed=True, facecolor='lightgray', edgecolor='gray', alpha=0.5)
        ax.add_patch(poly)

    # Create a custom colormap
    colors = ['#FFA07A', '#FF7F50', '#FF6347', '#FF4500', '#FF0000']
    cmap = LinearSegmentedColormap.from_list('custom', colors, N=len(colors))

    # Plot one bubble per country; all bubbles share one normalization so the
    # colors match the colorbar.
    max_count = max(country_counts.values(), default=0)
    norm = plt.Normalize(vmin=0, vmax=max_count if max_count > 0 else 1)
    for country, count in country_counts.most_common():
        if country not in country_coords:
            continue
        lat, lon = country_coords[country]
        size = (count / max_count) * 1000 if max_count else 0  # Increased size for better visibility
        plt.scatter(lon, lat, s=size, c=[count], cmap=cmap, norm=norm,
                    alpha=0.7, edgecolors='black', linewidth=0.5)

        # Label all locations
        plt.annotate(f"{country} ({count})", (lon, lat),
                     xytext=(5, 5), textcoords="offset points",
                     fontsize=10, fontweight='bold',
                     bbox=dict(facecolor='white', edgecolor='none', alpha=0.7, pad=0.5))

    # Add colorbar
    sm = plt.cm.ScalarMappable(cmap=cmap, norm=norm)
    sm.set_array([])
    cbar = plt.colorbar(sm, ax=ax, label='Number of Publications', orientation='vertical', shrink=0.7)
    cbar.ax.tick_params(labelsize=14)
    cbar.set_label('Number of Publications', fontsize=18, labelpad=15)

    plt.title('World Map of Publications', fontsize=28, fontweight='bold', pad=20)
    plt.xlim(-180, 180)
    plt.ylim(-90, 90)
    plt.xlabel('Longitude', fontsize=18)
    plt.ylabel('Latitude', fontsize=18)
    ax.set_xticks(np.arange(-180, 181, 60))
    ax.set_yticks(np.arange(-90, 91, 30))
    ax.tick_params(axis='both', which='major', labelsize=14)
    ax.grid(color='gray', linestyle='--', linewidth=0.5, alpha=0.5)
    plt.tight_layout()

    # Save the chart
    plt.savefig(os.path.join(output_dir, 'world_map_publications_heatmap.png'), dpi=300, bbox_inches='tight')
    plt.close()

    print("World map of publications heatmap created and saved.")

def create_world_map_publications(bibtex_records, output_dir, prefix=''):
    # Load world map data. geopandas.datasets was removed in GeoPandas 1.0, so the
    # equivalent Natural Earth 1:110m country polygons are fetched directly.
    world_url = "https://naciscdn.org/naturalearth/110m/cultural/ne_110m_admin_0_countries.zip"
    world = gpd.read_file(world_url).rename(columns={'NAME': 'name'})
    known_countries = world['name'].tolist()

    # Count publications by resolved country, keeping unmatched values visible.
    country_counts, unmatched, total_addresses = aggregate_country_counts(
        bibtex_records, known_countries
    )

    # Merge publication counts with world map data
    world['publications'] = world['name'].map(country_counts)

    resolved = sum(country_counts.values())
    if unmatched:
        top_unmatched = ', '.join(f"{value} ({count})" for value, count in unmatched.most_common(5))
        print(f"Unresolved address suffixes ({len(unmatched)} unique): {top_unmatched}")
    print(f"Resolved {resolved}/{total_addresses} address records to {len(country_counts)} countries.")

    # Create the map
    fig, ax = plt.subplots(figsize=(20, 10))
    world.plot(column='publications', ax=ax, legend=True,
               legend_kwds={'label': 'Number of Publications', 'orientation': 'horizontal'},
               missing_kwds={'color': 'lightgrey'})

    plt.title(f'{prefix}World Map of Publications', fontsize=20)
    plt.axis('off')
    plt.tight_layout()
    plt.savefig(f'{output_dir}/{prefix}world_map_publications.png', dpi=300, bbox_inches='tight')
    plt.close()

    print(f"World map of publications created and saved as {prefix}world_map_publications.png")

def main():
    # Adjust the path to work from the Scripts/ folder
    json_file_path = os.path.join('..', 'Initial_Files', 'FORMIS_2024_July_Bibtex.json')
    bibtex_records = load_json_data(json_file_path)

    output_dir = os.path.join('..', 'Visualizations')
    os.makedirs(output_dir, exist_ok=True)

    create_world_map_heatmap(bibtex_records, output_dir)
    create_world_map_publications(bibtex_records, output_dir)

if __name__ == "__main__":
    main()