// Orte der Seite. Hier anpassen, sonst nirgends.
// region: "galapagos" | "kueste" | "anden" | "amazonas"
// meer:   Punkt auf dem Wasser für Meerestemperatur und Wellen (nur Küste/Inseln), sonst null
// Der Block zwischen den eckigen Klammern muss gültiges JSON bleiben, update.py liest ihn mit.
window.ORTE = [
  {"name": "Puerto Ayora", "region": "galapagos", "lat": -0.744, "lon": -90.313, "hoehe": 10,   "meer": [-0.75, -90.31]},
  {"name": "Manta",        "region": "kueste",    "lat": -0.950, "lon": -80.716, "hoehe": 10,   "meer": [-0.94, -80.90]},
  {"name": "Puerto López", "region": "kueste",    "lat": -1.553, "lon": -80.810, "hoehe": 10,   "meer": [-1.55, -80.85]},
  {"name": "Montañita",    "region": "kueste",    "lat": -1.827, "lon": -80.753, "hoehe": 10,   "meer": [-1.83, -80.80]},
  {"name": "Cuenca",       "region": "anden",     "lat": -2.900, "lon": -79.005, "hoehe": 2560, "meer": null},
  {"name": "Quito",        "region": "anden",     "lat": -0.180, "lon": -78.468, "hoehe": 2850, "meer": null},
  {"name": "Baños",        "region": "anden",     "lat": -1.397, "lon": -78.423, "hoehe": 1820, "meer": null},
  {"name": "Tena",         "region": "amazonas",  "lat": -0.994, "lon": -77.813, "hoehe": 510,  "meer": null},
  {"name": "Coca",         "region": "amazonas",  "lat": -0.450, "lon": -76.997, "hoehe": 300,  "meer": null}
];
