"""Deterministic sample collection used by the demo, CLI and tests."""


def seed_platform(platform):
    catalog = platform.catalog
    ada = catalog.add_artist("Ada Marlow", 1820, 1891, "British",
                             "Landscape painter of river valleys.")
    kenji = catalog.add_artist("Kenji Sato", 1902, 1978, "Japanese",
                               "Bronze sculptor.")
    lucia = catalog.add_artist("Lucia Ferrer", 1755, 1830, "Spanish",
                               "Ceramicist and tile maker.")
    omar = catalog.add_artist("Omar Haddad", 1888, 1954, "Egyptian",
                              "Photographer of city life.")
    unknown = catalog.add_artist("Unknown Maker", None, None, "",
                                 "Anonymous makers.")

    north = catalog.add_gallery("North Wing", floor=1, capacity=120,
                                theme="Painting", climate_controlled=True)
    court = catalog.add_gallery("Sculpture Court", floor=1, capacity=80,
                                theme="Sculpture")
    archive = catalog.add_gallery("Archive Room", floor=2, capacity=40,
                                  theme="Manuscripts and photographs",
                                  climate_controlled=True)

    rows = [
        ("River at Dawn", "Painting", "Oil on canvas", 1864, ada, north,
         "1962.0001", 45000000, 18.5, "Excellent", "OnDisplay",
         "A river valley at first light.", ["river", "landscape", "dawn"]),
        ("Harbour Fog", "Painting", "Oil on board", 1871, ada, north,
         "1962.0002", 28000000, 9.0, "Good", "OnDisplay",
         "Fishing boats in morning fog.", ["harbour", "fog", "boats"]),
        ("Standing Figure", "Sculpture", "Bronze", 1936, kenji, court,
         "1975.0010", 62000000, 240.0, "Excellent", "OnDisplay",
         "A bronze figure with raised arms.", ["bronze", "figure"]),
        ("Reclining Form", "Sculpture", "Bronze", 1948, kenji, court,
         "1975.0011", 54000000, 180.0, "Good", "OnDisplay",
         "Abstract reclining bronze form.", ["bronze", "abstract"]),
        ("Blue Tile Panel", "Ceramic", "Glazed earthenware", 1798, lucia, north,
         "1980.0020", 12000000, 35.0, "Fair", "OnDisplay",
         "Cobalt blue tile panel with floral motifs.", ["tile", "blue", "floral"]),
        ("Market Street, Noon", "Photograph", "Silver gelatin print", 1924, omar,
         archive, "1990.0030", 6500000, 0.4, "Good", "OnDisplay",
         "A crowded market street at noon.", ["city", "market", "street"]),
        ("Night Tram", "Photograph", "Silver gelatin print", 1931, omar, archive,
         "1990.0031", 7200000, 0.4, "Fragile", "InStorage",
         "A tram crossing a bridge at night.", ["city", "night", "bridge"]),
        ("Illuminated Atlas", "Manuscript", "Ink and gold on parchment", 1540,
         unknown, archive, "1955.0005", 98000000, 6.2, "Fragile", "InStorage",
         "Hand drawn atlas with gilded coastlines.", ["atlas", "maps", "gold"]),
        ("Carved Cedar Chest", "Furniture", "Cedar and brass", 1680, unknown,
         court, "1970.0040", 19000000, 55.0, "Poor", "InStorage",
         "Chest with carved geometric panels.", ["cedar", "carved"]),
        ("Silver Astrolabe", "Instrument", "Silver and brass", 1625, unknown,
         archive, "1968.0050", 34000000, 2.1, "Good", "OnDisplay",
         "Engraved astrolabe for navigation.", ["navigation", "silver"]),
        ("Woven River Tapestry", "Textile", "Wool and silk", 1712, lucia, north,
         "1985.0060", 26000000, 22.0, "Fair", "OnDisplay",
         "Tapestry showing a river procession.", ["river", "tapestry", "silk"]),
        ("Stone Boundary Marker", "Archaeology", "Limestone", -450, unknown,
         court, "1949.0001", 15000000, 320.0, "Fair", "OnDisplay",
         "Inscribed limestone boundary marker.", ["stone", "inscription"]),
    ]
    artifacts = {}
    for (title, category, medium, year, artist, gallery, accession,
         value, weight, condition, status, description, tags) in rows:
        artifact = catalog.add_artifact(
            title=title, category=category, medium=medium, year_created=year,
            artist_id=artist.id, gallery_id=gallery.id if status == "OnDisplay" else "",
            accession_number=accession, value_cents=value, weight_kg=weight,
            condition=condition, status=status, description=description, tags=tags)
        artifacts[title] = artifact

    exhibition = platform.exhibitions.create_exhibition(
        name="Rivers and Cities", gallery_id=north.id,
        start_date="2026-05-01", end_date="2026-09-30",
        curator="Priya Nair", description="Water, trade and urban life.",
        ticket_price_cents=1500,
        artifact_ids=[artifacts["River at Dawn"].id,
                      artifacts["Woven River Tapestry"].id])
    platform.exhibitions.create_exhibition(
        name="Bronze Forms", gallery_id=court.id,
        start_date="2026-06-01", end_date="2026-10-15",
        curator="Tomas Lind", description="Twentieth century bronze work.",
        ticket_price_cents=1200,
        artifact_ids=[artifacts["Standing Figure"].id,
                      artifacts["Reclining Form"].id])

    platform.provenance.add_event(
        artifacts["River at Dawn"].id, "1864-06-01", "Ada Marlow",
        event_type="Created", location="York")
    platform.provenance.add_event(
        artifacts["River at Dawn"].id, "1902-03-14", "Marlow Family Trust",
        event_type="Transferred", location="London")
    platform.provenance.add_event(
        artifacts["River at Dawn"].id, "1962-01-20", "City Museum",
        event_type="Donated", location="City Museum")

    platform.conservation.schedule(
        artifacts["Carved Cedar Chest"].id, "Mina Park",
        "Stabilise split panels and clean brass fittings",
        start_date="2026-04-01", end_date="2026-05-15", cost_cents=180000)
    platform.loans.create_loan(
        artifacts["Silver Astrolabe"].id, "Harbour Maritime Museum",
        start_date="2027-01-10", end_date="2027-04-10",
        insurance_cents=34000000)

    membership = platform.ticketing.create_membership(
        "Grace Hopper", "grace@example.org", "Patron", start_date="2026-01-01")
    platform.ticketing.book_tickets(
        exhibition.id, "Grace Hopper", "2026-06-01", quantity=2,
        membership_id=membership.id)
    platform.ticketing.book_tickets(
        exhibition.id, "Alan Turing", "2026-06-01", quantity=3)
    platform.ticketing.record_donation(
        "Marlow Family Trust", 5000000, "2026-02-01", purpose="Conservation")
    platform.ticketing.record_donation(
        "Anonymous Benefactor", 2500000, "2026-03-01",
        purpose="Acquisitions", anonymous=True)
    return platform
