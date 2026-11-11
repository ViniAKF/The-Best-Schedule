"""The salon's starting catalog, loaded by `flask seed`.

Admins can change prices, durations and add or remove services later on /admin/services.
Keywords help the search understand synonyms and Portuguese terms.
"""

AREAS = [
    ("Hair", "Cuts, blow-dry, coloring and hair treatments."),
    ("Barber", "Men's cuts, beard trims and hot towel shaves."),
    ("Nails", "Manicure, pedicure, gel and nail art."),
    ("Facial aesthetics", "Skin care, eyebrows and lashes."),
    ("Massage", "Relaxing and therapeutic massages."),
]

# (area, name, minutes, price in R$, description, keywords)
SERVICES = [
    ("Hair", "Women's haircut", 60, 90, "Cut and finish with blow-dry.", "cut corte cabelo feminino hair"),
    ("Hair", "Blow-dry", 45, 60, "Wash and blow-dry styling.", "escova brushing styling"),
    ("Hair", "Hair coloring", 120, 220, "Full color with toning.", "tintura pintar color dye coloração"),
    ("Hair", "Highlights", 150, 280, "Highlights or balayage.", "luzes mechas balayage"),
    ("Hair", "Hydration treatment", 45, 80, "Deep conditioning for dry hair.", "hidratação tratamento treatment"),
    ("Hair", "Keratin straightening", 180, 300, "Progressive brush for smooth hair.", "progressiva alisamento keratin"),
    ("Barber", "Men's haircut", 30, 50, "Classic or modern cut.", "cut corte masculino cabelo haircut fade"),
    ("Barber", "Beard trim", 30, 35, "Beard shaping and finishing.", "barba beard"),
    ("Barber", "Haircut and beard", 60, 75, "Men's haircut plus beard trim.", "corte barba combo"),
    ("Barber", "Hot towel shave", 30, 45, "Traditional razor shave.", "barbear navalha shave"),
    ("Barber", "Kids' haircut", 30, 40, "Haircut for children up to 12.", "infantil criança kids corte"),
    ("Nails", "Manicure", 45, 35, "Nail care and polish for hands.", "unha mão unhas nails"),
    ("Nails", "Pedicure", 45, 40, "Nail care and polish for feet.", "unha pé unhas feet"),
    ("Nails", "Manicure and pedicure", 90, 70, "Hands and feet together.", "unha pé mão combo"),
    ("Nails", "Gel nails", 90, 120, "Gel extension or coating.", "unha gel alongamento"),
    ("Nails", "Nail art", 30, 25, "Decoration on top of polish.", "decoração unha desenho"),
    ("Facial aesthetics", "Skin cleansing", 60, 150, "Deep facial cleansing.", "limpeza de pele facial rosto"),
    ("Facial aesthetics", "Eyebrow design", 30, 45, "Shaping with wax or tweezers.", "sobrancelha design brows"),
    ("Facial aesthetics", "Eyebrow tinting", 30, 40, "Henna or tint for brows.", "sobrancelha henna tint"),
    ("Facial aesthetics", "Eyelash extension", 120, 180, "Strand-by-strand lashes.", "cílios lashes extensão"),
    ("Facial aesthetics", "Facial hydration", 45, 110, "Moisturizing facial treatment.", "hidratação facial rosto pele"),
    ("Massage", "Relaxing massage", 60, 140, "Full body relaxing massage.", "massagem relaxante relax"),
    ("Massage", "Lymphatic drainage", 60, 150, "Reduces swelling and fluid retention.", "drenagem linfática massagem"),
    ("Massage", "Shaping massage", 60, 150, "Firm massage for body contouring.", "modeladora massagem"),
    ("Massage", "Hot stone massage", 75, 180, "Relaxing massage with heated stones.", "pedras quentes massagem"),
]

# Weekly schedule used for demo staff and as the default for new staff sign-ups:
# Monday to Saturday, 09:00-12:00 and 13:00-18:00 (lunch break in between).
DEFAULT_HOURS = [(day, "09:00", "12:00") for day in range(6)] + [
    (day, "13:00", "18:00") for day in range(6)
]

# (name, email, area, job title, bio, services) for `flask seed --demo`
DEMO_TEAM = [
    ("Carlos Mendes", "carlos@thebestschedule.com", "Barber", "Barber", "Classic cuts and beard design.",
     ["Men's haircut", "Beard trim", "Haircut and beard", "Hot towel shave", "Kids' haircut"]),
    ("Bruno Ferreira", "bruno@thebestschedule.com", "Barber", "Barber", "Fades and modern cuts.",
     ["Men's haircut", "Beard trim", "Haircut and beard", "Kids' haircut"]),
    ("Fernanda Rocha", "fernanda@thebestschedule.com", "Hair", "Hairdresser", "Color and cut specialist.",
     ["Women's haircut", "Blow-dry", "Hair coloring", "Highlights", "Hydration treatment",
      "Keratin straightening", "Men's haircut"]),
    ("Ana Lima", "ana@thebestschedule.com", "Nails", "Manicurist", "Gel nails and nail art.",
     ["Manicure", "Pedicure", "Manicure and pedicure", "Gel nails", "Nail art"]),
    ("Marina Duarte", "marina@thebestschedule.com", "Facial aesthetics", "Esthetician", "Skin care and lashes.",
     ["Skin cleansing", "Eyebrow design", "Eyebrow tinting", "Eyelash extension", "Facial hydration"]),
    ("Lucas Prado", "lucas@thebestschedule.com", "Massage", "Massage therapist", "Relaxing and therapeutic massage.",
     ["Relaxing massage", "Lymphatic drainage", "Shaping massage", "Hot stone massage"]),
]
