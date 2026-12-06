"""Parse the official daily XML file into raw rows (strings exactly as published).

File layout (official FAQ on prix-carburants.gouv.fr/rubrique/opendata/):

    <pdv id="13001004" latitude="4329600" longitude="537400" cp="13001" pop="R">
      <adresse>...</adresse> <ville>...</ville>
      <prix nom="Gazole" id="1" maj="2026-12-05T08:30:00" valeur="1.975"/>
      <rupture nom="E10" id="5" debut="2026-12-05T17:30:30" fin="" type="temporaire"/>
      <fermeture type="T" debut="..." fin=""/>
    </pdv>

One output row per station + fuel:
- every <prix> gives a priced row;
- an ONGOING temporary shortage (type="temporaire", empty fin) of a fuel that has no <prix>
  gives a row with no price: the source removes the price while a fuel is out of stock;
- permanent shortages (type="definitive") and untyped ones (all from before 2018 in the files
  we checked) mean the station no longer sells that fuel, so they are not rows;
- a shortage that already ended (fin set) is ignored.
"""

from __future__ import annotations

import logging
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field

log = logging.getLogger(__name__)


@dataclass
class RawFuelRow:
    station_id: str | None
    fuel: str | None
    price: str | None = None
    price_updated: str | None = None
    shortage_start: str | None = None
    latitude: str | None = None
    longitude: str | None = None
    postcode: str | None = None
    road_type: str | None = None
    address: str | None = None
    city: str | None = None
    station_closed: bool = False


@dataclass
class ParsedFeed:
    rows: list[RawFuelRow] = field(default_factory=list)
    stations: int = 0


def _is_ongoing(element: ET.Element) -> bool:
    return not (element.get("fin") or "").strip()


def parse_daily_xml(xml_bytes: bytes) -> ParsedFeed:
    """XML bytes (the encoding is declared in the file: ISO-8859-1) -> raw rows."""
    root = ET.fromstring(xml_bytes)
    feed = ParsedFeed()
    for pdv in root.iter("pdv"):
        feed.stations += 1
        station = {
            "station_id": pdv.get("id"),
            "latitude": pdv.get("latitude"),
            "longitude": pdv.get("longitude"),
            "postcode": pdv.get("cp"),
            "road_type": pdv.get("pop"),
            "address": pdv.findtext("adresse"),
            "city": pdv.findtext("ville"),
            "station_closed": any(_is_ongoing(f) for f in pdv.findall("fermeture")),
        }
        priced: set[str | None] = set()
        for prix in pdv.findall("prix"):
            fuel = prix.get("nom")
            priced.add(fuel)
            feed.rows.append(
                RawFuelRow(
                    fuel=fuel, price=prix.get("valeur"), price_updated=prix.get("maj"), **station
                )
            )
        for rupture in pdv.findall("rupture"):
            fuel = rupture.get("nom")
            if rupture.get("type") == "temporaire" and _is_ongoing(rupture) and fuel not in priced:
                priced.add(fuel)  # one row per fuel even if a shortage is listed twice
                feed.rows.append(
                    RawFuelRow(fuel=fuel, shortage_start=rupture.get("debut"), **station)
                )
    log.info("Parsed %d stations, %d station+fuel rows", feed.stations, len(feed.rows))
    return feed
