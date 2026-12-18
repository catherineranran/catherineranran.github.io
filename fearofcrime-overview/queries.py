"""OpenAlex searches for the fear-of-crime map, used by update.py every week.

OpenAlex charges more for searches with more than 5 boolean operators, so each query
stays at 5 or fewer. The first build (18 Dec 2026) used two of these (the first two)
plus Crossref searches; see README.md."""
# (label, OpenAlex search field, query)
QUERIES = [
    ("fear of crime (title)", "title",
     '"fear of crime" OR "fear of victimization" OR "worry about crime" OR "crime fear"'),
    ("perceived safety", "title_and_abstract",
     '("perceived safety" OR "feelings of safety" OR "feeling unsafe") AND (crime OR victimization)'),
    ("virtual reality", "title_and_abstract", '"virtual reality" AND ("fear of crime" OR "perceived safety")'),
    ("experience sampling", "title_and_abstract",
     '("experience sampling" OR smartphone OR "ecological momentary") AND "fear of crime"'),
    ("environment", "title_and_abstract",
     '("street lighting" OR "street view" OR CPTED OR "green space") AND ("fear of crime" OR "perceived safety")'),
    ("online and gendered fear", "title_and_abstract",
     '"fear of cybercrime" OR "fear of online victimization" OR "fear of sexual violence"'),
]
