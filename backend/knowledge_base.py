from __future__ import annotations

import re
from typing import Dict, List

# Default fallback if a disease does not exist in the curated knowledge.
DEFAULT_DETAILS: Dict[str, List[str]] = {
    "symptoms": [
        "Visible abnormalities on leaves",
        "Discoloration or spotting",
        "Growth or yield impact",
    ],
    "causes": [
        "Pathogen presence",
        "Environmental stress",
        "Pest activity",
    ],
    "solutions": [
        "Remove affected parts",
        "Improve airflow and watering practices",
        "Use recommended treatment if needed",
    ],
}

# Enriched canonical knowledge base for the provided 41 classes.
# Keys should be normalized (lowercase, non-alphanum collapsed) by _norm().
DISEASE_KNOWLEDGE: Dict[str, Dict[str, List[str]]] = {
    # 0 American Bollworm on Cotton
    "american bollworm on cotton": {
        "scientific_name": "Helicoverpa armigera",
        "symptoms": [
            "Chewed bolls and flowers",
            "Frass (fecal pellets) near feeding sites",
            "Holes in bolls and damaged lint",
        ],
        "causes": [
            "Larval feeding of American bollworm",
            "Warm conditions favor larval development",
        ],
        "solutions": [
            "Scout plants and remove heavily infested bolls",
            "Introduce natural enemies (parasitoids)",
            "Apply targeted insecticide when ETL reached",
        ],
        "stages": {
            "egg": {"display": "Egg", "visual_clues": ["tiny round/oval cream eggs on leaves"]},
            "early_instar": {"display": "Early instar", "visual_clues": ["small green caterpillar, minor chewing"]},
            "late_instar": {"display": "Late instar", "visual_clues": ["larger striped caterpillar, heavy feeding, frass"]},
            "pupa": {"display": "Pupa", "visual_clues": ["in soil, rarely seen on plants"]},
            "adult": {"display": "Moth", "visual_clues": ["mottled brown moth, nocturnal"]},
        },
        "damage_features": ["frass", "chewed bolls", "bore holes into flowers"],
        "severity_thresholds": {"low": 1, "medium": 2, "high": 5},
        "management_tips": {
            "low": "Continue monitoring; conserve natural enemies.",
            "medium": "Use biocontrol and spot sprays if necessary.",
            "high": "Apply registered insecticide and rotate modes of action.",
        },
    },

    # 1 Anthracnose on Cotton
    "anthracnose on cotton": {
        "scientific_name": "Colletotrichum spp.",
        "symptoms": [
            "Dark sunken lesions on stems and bolls",
            "Stem cankers and boll rot",
            "Black fungal fruiting bodies in lesions",
        ],
        "causes": [
            "Fungal infection favored by wet conditions",
            "Infected seed or crop residues",
        ],
        "solutions": [
            "Remove infected debris; rotate crops",
            "Use resistant varieties if available",
            "Fungicide application at first signs in high-pressure fields",
        ],
        "damage_features": ["sunken lesions", "fruiting bodies", "boll rot"],
        "management_tips": {
            "low": "Sanitation and monitoring.",
            "medium": "Consider targeted fungicide and remove infected bolls.",
            "high": "Implement crop rotation and strict sanitation; consult extension.",
        },
    },

    # 2 Army worm (general)
    "army worm": {
        "scientific_name": "Spodoptera spp. / Mythimna spp.",
        "symptoms": [
            "Defoliation, ragged leaves",
            "Windowpane feeding on young leaves",
            "Large numbers moving in bands",
        ],
        "causes": [
            "Larval feeding of armyworm species",
            "Fence-line or grassy hosts nearby",
        ],
        "solutions": [
            "Handpick/beat trays in small plots",
            "Biocontrols and spot insecticide treatments",
        ],
        "stages": {
            "egg": {"display": "Egg mass", "visual_clues": ["small clustered eggs on underside of leaves"]},
            "larva": {"display": "Larva (caterpillar)", "visual_clues": ["striped caterpillar, chews foliage"]},
            "pupa": {"display": "Pupa", "visual_clues": ["in soil; not usually on foliage"]},
            "adult": {"display": "Moth", "visual_clues": ["nocturnal moth"]},
        },
        "damage_features": ["heavy defoliation", "shot-holes", "banded movement"],
        "severity_thresholds": {"low": 1, "medium": 5, "high": 15},
        "management_tips": {
            "low": "Monitor and conserve predators.",
            "medium": "Spot treatments and biologicals.",
            "high": "Coordinate larger-scale treatment; consult extension.",
        },
    },

    # 3 Bacterial Blight in Rice
    "bacterial blight in rice": {
        "scientific_name": "Xanthomonas oryzae pv. oryzae",
        "symptoms": [
            "Water-soaked streaks on leaves that turn yellow-brown",
            "Blighting from leaf tip",
            "Reduced tillering and yield",
        ],
        "causes": [
            "Bacterial infection favored by splashing water and wind",
            "Infected seed or volunteer hosts",
        ],
        "solutions": [
            "Use clean seed and tolerant varieties",
            "Field sanitation and water management",
            "Copper-based bactericides where appropriate",
        ],
        "damage_features": ["water-soaked lesions", "blighting", "reduced grain fill"],
        "management_tips": {
            "low": "Use tolerant varieties and clean seed.",
            "medium": "Improve drainage and sanitation.",
            "high": "Integrated measures; consult local recommendations.",
        },
    },

    # 4 Brownspot
    "brownspot": {
        "symptoms": [
            "Brownish spots on leaves, often circular",
            "Progressive necrosis and leaf drop in severe cases",
        ],
        "causes": [
            "Fungal pathogens or nutrient imbalance depending on host",
            "Stress conditions worsening symptoms",
        ],
        "solutions": [
            "Correct nutrition and irrigation",
            "Fungicide if pathogen confirmed",
            "Sanitation to remove infected tissue",
        ],
        "damage_features": ["brown lesions", "necrosis"],
        "management_tips": {"low": "Monitor; improve plant health", "medium": "Consider fungicide", "high": "Field-level management"},
    },

    # 5 Common_Rust
    "common rust": {
        "scientific_name": "Puccinia sorghi",
        "symptoms": [
            "Reddish-brown pustules on leaf surface",
            "Chlorosis around pustules",
            "Premature leaf senescence",
        ],
        "causes": [
            "Rust fungus under warm, humid conditions",
            "Airborne spore spread",
        ],
        "solutions": [
            "Plant resistant hybrids",
            "Fungicide application under high pressure",
            "Destroy volunteer hosts",
        ],
        "damage_features": ["pustules (uredia)", "chlorosis"],
        "management_tips": {
            "low": "Monitor and plant resistant varieties.",
            "medium": "Fungicide based on thresholds/forecast.",
            "high": "Intensive fungicide + cultural controls.",
        },
    },

    # 6 Cotton Aphid
    "cotton aphid": {
        "scientific_name": "Aphis gossypii",
        "symptoms": [
            "Clusters of small aphids on underside of leaves and young shoots",
            "Sticky honeydew and sooty mold",
            "Leaf curling and stunting",
        ],
        "causes": [
            "Rapid aphid reproduction under warm, dry conditions",
            "Loss of natural enemies",
        ],
        "solutions": [
            "Encourage predators (lady beetles, lacewings)",
            "Apply selective insecticides if threshold reached",
            "Avoid excessive nitrogen fertilization",
        ],
        "stages": {
            "nymph": {"display": "Nymph", "visual_clues": ["tiny, wingless, pale"]},
            "adult": {"display": "Adult", "visual_clues": ["winged or wingless, pear-shaped body"]},
        },
        "damage_features": ["honeydew", "sooty mold", "leaf curling"],
        "severity_thresholds": {"low": 5, "medium": 20, "high": 50},
        "management_tips": {
            "low": "Conserve natural enemies.",
            "medium": "Use selective control measures.",
            "high": "Apply targeted insecticide and rotate chemistries.",
        },
    },

    # 7 Flag Smut
    "flag smut": {
        "scientific_name": "Urocystis agropyri",
        "symptoms": [
            "Dark streaks or smut sori on leaves",
            "Stunted seedlings and tiller death",
        ],
        "causes": [
            "Fungal infection from contaminated seed/residues",
            "Cool, moist soil favoring infection",
        ],
        "solutions": [
            "Use clean seed and resistant varieties",
            "Seed treatments and crop rotation",
        ],
        "management_tips": {"low": "Use clean seed", "medium": "Seed treatment", "high": "Combine measures"},
    },

    # 8 Gray_Leaf_Spot
    "gray leaf spot": {
        "scientific_name": "Cercospora zeae-maydis",
        "symptoms": [
            "Rectangular gray lesions parallel to veins",
            "Lesions coalesce causing blight",
        ],
        "causes": [
            "Fungal spores in warm, humid weather",
            "Infected residue carryover",
        ],
        "solutions": [
            "Crop rotation and residue management",
            "Plant resistant hybrids",
            "Fungicide at VT–R1 if high pressure",
        ],
        "damage_features": ["rectangular lesions", "premature senescence"],
        "management_tips": {"low": "Rotate and manage residue", "medium": "Resistant hybrids", "high": "Fungicide + cultural controls"},
    },

    # 9 Healthy Maize
    "healthy maize": {
        "symptoms": ["No visible disease or pest symptoms; green turgid leaves"],
        "causes": ["Healthy crop status"],
        "solutions": ["Maintain balanced nutrition and scouting"],
        "management_tips": {"low": "Maintain good agronomy; regular scouting"},
    },

    # 10 Healthy Wheat
    "healthy wheat": {
        "symptoms": ["No visible disease; normal leaf color and growth"],
        "causes": ["Healthy crop"],
        "solutions": ["Continue best management practices"],
        "management_tips": {"low": "Continue monitoring and balanced nutrition"},
    },

    # 11 Healthy cotton
    "healthy cotton": {
        "symptoms": ["Healthy leaves, normal boll set"],
        "causes": ["No infection/pest pressure observed"],
        "solutions": ["Maintain integrated management and scouting"],
        "management_tips": {"low": "Keep agronomy practices and monitor regularly"},
    },

    # 12 Leaf Curl
    "leaf curl": {
        "scientific_name": "Begomovirus complex",
        "symptoms": [
            "Upward curling and puckering of leaves",
            "Reduced leaf size and stunting",
            "Flower/boll drop in severe cases",
        ],
        "causes": [
            "Begomovirus transmitted by whitefly",
            "High whitefly pressure and infected hosts nearby",
        ],
        "solutions": [
            "Manage whiteflies (IPM, sticky traps, oils)",
            "Rogue infected plants early",
            "Plant tolerant varieties where available",
        ],
        "damage_features": ["leaf curling", "stunting", "yield loss"],
        "management_tips": {"low": "Manage vectors; monitor", "medium": "Remove infected plants", "high": "Use tolerant cultivars"},
    },

    # 13 Leaf smut
    "leaf smut": {
        "symptoms": [
            "Black spore sori on leaf surface",
            "Leaf streaking and necrosis",
        ],
        "causes": [
            "Fungal infection favored by humidity",
        ],
        "solutions": [
            "Use clean seed and rotate crops",
            "Improve canopy airflow",
        ],
        "management_tips": {"low": "Monitor", "medium": "Cultural controls", "high": "Seed treatment/rotation"},
    },

    # 14 Mosaic sugarcane
    "mosaic sugarcane": {
        "symptoms": [
            "Mosaic or mottled leaf patterns",
            "Stunted growth and yield reduction",
        ],
        "causes": [
            "Viral infection often vectored by aphids",
        ],
        "solutions": [
            "Use virus-free planting material",
            "Control aphid vectors",
        ],
        "management_tips": {"low": "Use clean seed", "medium": "Vector control", "high": "Replace infected plantings"},
    },

    # 15 RedRot sugarcane
    "redrot sugarcane": {
        "symptoms": [
            "Red internal discoloration of stalks",
            "Top rot and wilting",
        ],
        "causes": [
            "Fungal infection (Colletotrichum falcatum)",
            "Injured stalks and poor sanitation",
        ],
        "solutions": [
            "Use resistant varieties",
            "Destroy infected stools and improve drainage",
        ],
        "management_tips": {"low": "Sanitation", "medium": "Replace infected material", "high": "Resistant varieties"},
    },

    # 16 RedRust sugarcane
    "redrust sugarcane": {
        "symptoms": ["Reddish pustules on leaves", "Premature leaf drying"],
        "causes": ["Rust fungus favored by humidity"],
        "solutions": ["Fungicide and resistant varieties"],
        "management_tips": {"low": "Monitor", "medium": "Apply fungicide", "high": "Use resistant cultivars"},
    },

    # 17 Rice Blast
    "rice blast": {
        "scientific_name": "Magnaporthe oryzae",
        "symptoms": [
            "Diamond-shaped lesions with gray centers on leaves",
            "Neck/panicle blast causing blanking",
        ],
        "causes": [
            "High humidity and dense canopy",
            "Susceptible varieties and infected seed",
        ],
        "solutions": [
            "Use resistant varieties",
            "Balanced N application and reduce leaf wetness",
            "Fungicide at booting if risk high",
        ],
        "damage_features": ["diamond lesions", "neck blast", "blanking"],
        "management_tips": {"low": "Resistant varieties", "medium": "Fungicide at flag stage", "high": "Integrated measures"},
    },

    # 18 Sugarcane Healthy
    "sugarcane healthy": {
        "symptoms": ["No visible disease; normal stalk color and turgor"],
        "causes": ["Healthy crop"],
        "solutions": ["Maintain good planting material and sanitation"],
        "management_tips": {"low": "Maintain best practices"},
    },

    # 19 Tungro
    "tungro": {
        "scientific_name": "Rice Tungro Virus (RTV) complex",
        "symptoms": [
            "Stunted plants with yellow-orange discoloration",
            "Reduced tillering and poor panicle formation",
        ],
        "causes": [
            "Virus complex transmitted by leafhoppers",
        ],
        "solutions": [
            "Use resistant/tolerant varieties",
            "Control leafhopper vectors",
            "Avoid early plantings in high-pressure areas",
        ],
        "management_tips": {"low": "Vector control", "medium": "Use tolerant varieties", "high": "Replace infected fields"},
    },

    # 20 Wheat Brown leaf Rust
    "wheat brown leaf rust": {
        "scientific_name": "Puccinia triticina",
        "symptoms": [
            "Brown pustules on leaves",
            "Chlorosis and reduced photosynthetic area",
        ],
        "causes": [
            "Fungal spores under favorable weather",
        ],
        "solutions": [
            "Plant resistant varieties",
            "Apply fungicide when early infection detected",
        ],
        "management_tips": {"low": "Resistant varieties", "medium": "Monitor and spray", "high": "Fungicide and cultural controls"},
    },

    # 21 Wheat Stem fly
    "wheat stem fly": {
        "symptoms": [
            "Deadheart in tillers and tunneling in stems",
            "Weak stems and lodging",
        ],
        "causes": [
            "Stem-boring flies laying eggs at plant base",
        ],
        "solutions": [
            "Crop rotation and timely sowing",
            "Seed treatment where recommended",
        ],
        "management_tips": {"low": "Cultural controls", "medium": "Seed treatment", "high": "Integrated pest management"},
    },

    # 22 Wheat aphid
    "wheat aphid": {
        "symptoms": [
            "Clusters of aphids on stems and leaves",
            "Honeydew and potential virus spread",
        ],
        "causes": ["Aphid feeding and vectoring of viruses"],
        "solutions": ["Conserve predators; apply thresholds-based sprays"],
        "stages": {"nymph": {"display": "Nymph"}, "adult": {"display": "Adult"}},
        "management_tips": {"low": "Conserve predators", "medium": "Selective insecticide", "high": "Coordinate control"},
    },

    # 23 Wheat black rust
    "wheat black rust": {
        "symptoms": ["Black/dark pustules on stems and leaves", "Severe defoliation in heavy infections"],
        "causes": ["Puccinia graminis infection; airborne spores"],
        "solutions": ["Plant resistant varieties; timely fungicide"],
        "management_tips": {"low": "Resistant varieties", "medium": "Fungicide", "high": "Field interventions"},
    },

    # 24 Wheat leaf blight
    "wheat leaf blight": {
        "symptoms": [
            "Irregular necrotic lesions on leaves",
            "Blighting of leaf tips and margins",
        ],
        "causes": ["Fungal complex favored by humidity"],
        "solutions": ["Rotate crops; use tolerant cultivars; fungicide when warranted"],
        "management_tips": {"low": "Rotate", "medium": "Tolerant cultivars", "high": "Fungicide"},
    },

    # 25 Wheat mite
    "wheat mite": {
        "symptoms": [
            "Speckled or bronzed leaves",
            "Stunting and reduced vigor in heavy infestations",
        ],
        "causes": ["Mite feeding (e.g., eriophyid or red mites)"],
        "solutions": ["Monitor; consider miticides in severe cases"],
        "management_tips": {"low": "Monitor", "medium": "Biological controls", "high": "Miticide under guidance"},
    },

    # 26 Wheat powdery mildew
    "wheat powdery mildew": {
        "symptoms": [
            "White powdery mycelial growth on leaf surface",
            "Distorted leaves and reduced photosynthesis",
        ],
        "causes": ["Erysiphe graminis under cool, humid nights"],
        "solutions": ["Resistant varieties; fungicide under high pressure"],
        "management_tips": {"low": "Resistant varieties", "medium": "Fungicide", "high": "Integrated approach"},
    },

    # 27 Wheat scab
    "wheat scab": {
        "symptoms": ["Bleached spikelets and shriveled kernels", "Off-odors from mycotoxins"],
        "causes": ["Fusarium spp. under wet weather at anthesis"],
        "solutions": ["Resistant varieties; adjust planting date; fungicide at flowering"],
        "management_tips": {"low": "Avoid susceptible varieties", "medium": "Fungicide timing", "high": "Integrated measures"},
    },

    # 28 Wheat Yellow Rust
    "wheat yellow rust": {
        "scientific_name": "Puccinia striiformis",
        "symptoms": [
            "Yellow-orange pustules in stripes on leaves",
            "Chlorosis around pustules",
        ],
        "causes": ["Cool, moist weather favoring stripe rust"],
        "solutions": ["Resistant varieties; timely fungicide"],
        "management_tips": {"low": "Resistant varieties", "medium": "Apply fungicide early", "high": "Integrated control"},
    },

    # 29 Wilt (general)
    "wilt": {
        "symptoms": [
            "Wilting of leaves and stems despite adequate soil moisture",
            "Vascular browning inside stems",
        ],
        "causes": ["Fungal/bacterial vascular pathogens (e.g., Fusarium, Verticillium) or nematodes"],
        "solutions": ["Use resistant varieties; soil health management; crop rotation"],
        "management_tips": {"low": "Sanitation", "medium": "Resistant varieties", "high": "Soil remediation"},
    },

    # 30 Yellow Rust Sugarcane
    "yellow rust sugarcane": {
        "symptoms": ["Yellowing streaks on leaves; pustules in severe cases"],
        "causes": ["Rust or other foliar pathogens"],
        "solutions": ["Resistant varieties and fungicide where appropriate"],
        "management_tips": {"low": "Monitor", "medium": "Fungicide", "high": "Replace susceptible varieties"},
    },

    # 31 bacterial_blight in Cotton
    "bacterial blight in cotton": {
        "scientific_name": "Xanthomonas citri? (cotton blight complex)",
        "symptoms": [
            "Water-soaked spots on leaves and bolls",
            "Boll spotting and reduced lint quality",
        ],
        "causes": ["Bacterial infection via splashing water and wounds"],
        "solutions": [
            "Remove infected plants; improve drainage",
            "Use clean seed and avoid overhead irrigation where possible",
        ],
        "management_tips": {"low": "Sanitation", "medium": "Avoid overhead irrigation", "high": "Replace infected stock"},
    },

    # 32 bollworm on Cotton (alias)
    "bollworm on cotton": {
        "scientific_name": "Helicoverpa/Heliothis spp.",
        "symptoms": [
            "Holes in bolls and squares",
            "Frass and shredded lint",
        ],
        "causes": ["Larval feeding (bollworm species)"],
        "solutions": ["Scout and treat when ETL reached; use parasitoids and Bt where appropriate"],
        "stages": {
            "egg": {"display": "Egg"},
            "larva": {"display": "Larva (instars)", "visual_clues": ["small to large caterpillars feeding on bolls"]},
            "pupa": {"display": "Pupa"},
            "adult": {"display": "Moth"},
        },
        "management_tips": {"low": "Monitor", "medium": "Biocontrols", "high": "Targeted insecticide"},
    },

    # 33 cotton mealy bug
    "cotton mealy bug": {
        "scientific_name": "Phenacoccus spp.",
        "symptoms": [
            "White waxy masses on stems and leaves",
            "Sooty mold on honeydew and stunted growth",
        ],
        "causes": ["Mealybug infestation; ants protecting colonies"],
        "solutions": [
            "Introduce natural enemies (Anagyrus, ladybirds)",
            "Use systemic insecticides where necessary and ant control",
        ],
        "stages": {
            "nymph": {"display": "Nymph", "visual_clues": ["small, mobile instars with waxy secretion"]},
            "adult": {"display": "Adult", "visual_clues": ["stationary white waxy female clusters"]},
        },
        "damage_features": ["wax masses", "sooty mold", "stunting"],
        "management_tips": {"low": "Promote natural enemies", "medium": "Spot control", "high": "Systemic treatment"},
    },

    # 34 cotton whitefly
    "cotton whitefly": {
        "scientific_name": "Bemisia tabaci",
        "symptoms": [
            "Whiteflies on underside of leaves",
            "Honeydew and sooty mold",
            "Leaf yellowing and reduced vigor",
        ],
        "causes": ["Whitefly populations under warm dry conditions"],
        "solutions": [
            "Yellow sticky traps; conserve natural enemies",
            "Avoid excessive sprays that kill predators",
        ],
        "stages": {
            "nymph": {"display": "Nymph (scale-like)"},
            "adult": {"display": "Adult (winged)"},
        },
        "damage_features": ["honeydew", "sooty mold", "chlorosis"],
        "severity_thresholds": {"low": 5, "medium": 20, "high": 50},
        "management_tips": {"low": "Monitor", "medium": "Biocontrols", "high": "Targeted insecticide"},
    },

    # 35 maize ear rot
    "maize ear rot": {
        "scientific_name": "Fusarium/Gibberella spp.",
        "symptoms": [
            "Moldy or discolored kernels on ears",
            "Shriveled kernels and musty odor; mycotoxin risk",
        ],
        "causes": [
            "Fungal infection favored by insect damage and moisture",
        ],
        "solutions": [
            "Harvest and dry promptly; remove infected ears",
            "Manage ear-feeding insects; use resistant hybrids",
        ],
        "management_tips": {"low": "Harvest early", "medium": "Manage insects and dry grain", "high": "Crop rotation and resistant hybrids"},
    },

    # 36 maize fall armyworm
    "maize fall armyworm": {
        "scientific_name": "Spodoptera frugiperda",
        "symptoms": [
            "Windowpane feeding on young leaves",
            "Shot-holes and frass in whorl",
            "Ragged leaves and damaged ears",
        ],
        "causes": ["Larval feeding of fall armyworm"],
        "solutions": [
            "Scout and target early instars; biocontrols",
            "Use recommended insecticide at egg hatch if thresholds crossed",
        ],
        "stages": {
            "egg": {"display": "Egg mass"},
            "early_instar": {"display": "Early instar", "visual_clues": ["small larvae in whorl"]},
            "late_instar": {"display": "Late instar", "visual_clues": ["large larvae and heavy feeding"]},
        },
        "damage_features": ["frass", "windowpane feeding", "shot-holes"],
        "severity_thresholds": {"low": 1, "medium": 3, "high": 10},
        "management_tips": {"low": "Monitor", "medium": "Biocontrols", "high": "Targeted insecticide"},
    },

    # 37 maize stem borer
    "maize stem borer": {
        "symptoms": [
            "Tunneling in stems, dead heart in young plants",
            "Weakened stalks and lodging",
        ],
        "causes": ["Stem-boring moth larvae"],
        "solutions": [
            "Rotate and remove residues; use parasitoids",
            "Stem borer resistant hybrids where available",
        ],
        "stages": {"egg": {"display": "Egg"}, "larva": {"display": "Larva"}, "adult": {"display": "Moth"}},
        "management_tips": {"low": "Cultural control", "medium": "Biological", "high": "Treat per recommendations"},
    },

    # 38 pink bollworm in cotton
    "pink bollworm in cotton": {
        "scientific_name": "Pectinophora gossypiella",
        "symptoms": [
            "Larvae bore into bolls and feed on seeds",
            "Misshapen bolls and lint staining",
        ],
        "causes": ["Pink bollworm larval feeding"],
        "solutions": [
            "Pheromone trapping and mating disruption",
            "Prompt removal of crop residues and timely harvest",
        ],
        "stages": {
            "egg": {"display": "Egg"},
            "larva": {"display": "Larva", "visual_clues": ["pinkish caterpillar inside boll"]},
            "pupa": {"display": "Pupa"},
            "adult": {"display": "Moth"},
        },
        "damage_features": ["seed feeding", "lint staining", "internal damage"],
        "severity_thresholds": {"low": 1, "medium": 3, "high": 10},
        "management_tips": {"low": "Monitor & traps", "medium": "Pheromone control", "high": "Integrated measures"},
    },

    # 39 red cotton bug
    "red cotton bug": {
        "scientific_name": "Dysdercus spp.",
        "symptoms": [
            "Red-brown bugs on bolls and squares",
            "Feeding punctures causing lint staining and boll abortion",
        ],
        "causes": ["Dysdercus spp. infestation, warm dry weather"],
        "solutions": [
            "Handpicking in small plots; destroy alternate hosts",
            "Apply insecticide when economic threshold reached",
        ],
        "damage_features": ["lint staining", "budding/boll abortion"],
        "management_tips": {"low": "Sanitation", "medium": "Handpick/spot spray", "high": "Field-level insecticide"},
    },

    # 40 thirps on cotton (thrips)
    "thirps on cotton": {
        "scientific_name": "Thysanoptera (Thrips)",
        "symptoms": [
            "Silvering and bronzing of leaves",
            "Distorted or curled young leaves and buds",
        ],
        "causes": ["Thrips feeding and vectoring viruses in some cases"],
        "solutions": [
            "Conserve predators and use reflective mulches",
            "Apply targeted insecticide when thresholds reached",
        ],
        "stages": {"nymph": {"display": "Nymph", "visual_clues": ["very small, pale"]}, "adult": {"display": "Adult", "visual_clues": ["slender, winged insect"]}},
        "damage_features": ["silvering", "distortion", "scarring on young tissue"],
        "severity_thresholds": {"low": 5, "medium": 15, "high": 50},
        "management_tips": {"low": "Conserve predators", "medium": "Reflective mulches/spot treatment", "high": "Targeted insecticide"},
    },
}



# --- Normalization helper (add this before any dictionaries use it) ---
def _norm(name: str) -> str:
    """
    Normalize a pest/disease name for dictionary lookup.
    Lowercases and strips whitespace.
    """
    return name.strip().lower()


# Optional synonyms to map dataset folder names to canonical entries
SYNONYMS: Dict[str, str] = {
    # Provided dataset label variants mapped to canonical names used above
    _norm("American Bollworm on Cotton"): "american bollworm on cotton",
    _norm("Anthracnose on Cotton"): "anthracnose on cotton",
    _norm("Army worm"): "army worm",
    _norm("Bacterial Blight in Rice"): "bacterial blight in rice",
    _norm("Brownspot"): "brownspot",
    _norm("Common_Rust"): "common rust",
    _norm("Cotton Aphid"): "cotton aphid",
    _norm("Flag Smut"): "flag smut",
    _norm("Gray_Leaf_Spot"): "gray leaf spot",
    _norm("Healthy Maize"): "healthy maize",
    _norm("Healthy Wheat"): "healthy wheat",
    _norm("Healthy cotton"): "healthy cotton",
    _norm("Leaf Curl"): "leaf curl",
    _norm("Leaf smut"): "leaf smut",
    _norm("Mosaic sugarcane"): "mosaic sugarcane",
    _norm("RedRot sugarcane"): "redrot sugarcane",
    _norm("RedRust sugarcane"): "redrust sugarcane",
    _norm("Rice Blast"): "rice blast",
    _norm("Sugarcane Healthy"): "sugarcane healthy",
    _norm("Tungro"): "tungro",
    _norm("Wheat Brown leaf Rust"): "wheat brown leaf rust",
    _norm("Wheat Stem fly"): "wheat stem fly",
    _norm("Wheat aphid"): "wheat aphid",
    _norm("Wheat black rust"): "wheat black rust",
    _norm("Wheat leaf blight"): "wheat leaf blight",
    _norm("Wheat mite"): "wheat mite",
    _norm("Wheat powdery mildew"): "wheat powdery mildew",
    _norm("Wheat scab"): "wheat scab",
    _norm("Wheat Yellow Rust"): "wheat yellow rust",
    _norm("Wilt"): "wilt",
    _norm("Yellow Rust Sugarcane"): "yellow rust sugarcane",
    _norm("bacterial_blight in Cotton"): "bacterial blight in cotton",
    _norm("bollworm on Cotton"): "bollworm on cotton",
    _norm("cotton mealy bug"): "cotton mealy bug",
    _norm("cotton whitefly"): "cotton whitefly",
    _norm("maize ear rot"): "maize ear rot",
    _norm("maize fall armyworm"): "maize fall armyworm",
    _norm("maize stem borer"): "maize stem borer",
    _norm("pink bollworm in cotton"): "pink bollworm in cotton",
    _norm("red cotton bug"): "red cotton bug",
    _norm("thirps on cotton"): "thirps on cotton",
}


def _norm(name: str) -> str:
    """Normalize disease names for matching: lowercase and collapse non-alphanum.

    Example: 'Common_Rust' -> 'common rust', 'Wheat___Yellow_Rust' -> 'wheat yellow rust'
    """
    s = name.lower()
    s = re.sub(r"[^a-z0-9]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def lookup_disease_details(name: str) -> Dict[str, List[str]]:
    """Return KB entry for the normalized name. Falls back to DEFAULT_DETAILS."""
    key = _norm(name)
    # map through synonyms to canonical key when possible
    if key in SYNONYMS:
        key = _norm(SYNONYMS[key])
    if key in DISEASE_KNOWLEDGE:
        return DISEASE_KNOWLEDGE[key]
    return DEFAULT_DETAILS
