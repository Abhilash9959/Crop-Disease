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


# Canonical disease knowledge base (add/extend as needed).
# Keys are canonical, lowercase names. Keep entries concise and high-signal.
DISEASE_KNOWLEDGE: Dict[str, Dict[str, List[str]]] = {
    # Cotton
    "red cotton bug": {
        "symptoms": [
            "Red-brown bugs on bolls and squares",
            "Feeding punctures causing lint staining",
            "Premature shedding of buds and bolls",
        ],
        "causes": [
            "Dysdercus spp. infestation",
            "Warm, dry weather favoring pest buildup",
            "Nearby alternate hosts and volunteer plants",
        ],
        "solutions": [
            "Remove crop residues and destroy alternate hosts",
            "Use pheromone traps and handpicking in small plots",
            "Apply recommended insecticide when ETL is reached",
        ],
    },
    "cotton aphid": {
        "symptoms": [
            "Sticky honeydew on leaves and bolls",
            "Sooty mold growth on honeydew",
            "Curling and yellowing of young leaves",
        ],
        "causes": [
            "Aphis gossypii colonies",
            "Dry weather and absence of natural enemies",
            "Excessive nitrogen fertilization",
        ],
        "solutions": [
            "Encourage natural predators (lady beetles, lacewings)",
            "Use reflective mulches or water sprays early",
            "Apply selective insecticides if populations exceed threshold",
        ],
    },
    "leaf curl": {
        "symptoms": [
            "Upward leaf curling and puckering",
            "Reduced leaf size and stunted growth",
            "Flower/boll drop in severe cases",
        ],
        "causes": [
            "Begomovirus transmitted by whiteflies",
            "Presence of infected alternative hosts",
            "High whitefly pressure in warm conditions",
        ],
        "solutions": [
            "Manage whiteflies with IPM (yellow sticky traps, oils)",
            "Rogue infected plants early to limit spread",
            "Use resistant/tolerant cultivars where available",
        ],
    },
    "cotton whitefly": {
        "symptoms": [
            "Whiteflies on undersides of leaves",
            "Honeydew and sooty mold",
            "Leaf yellowing and reduced vigor",
        ],
        "causes": [
            "Bemisia tabaci populations",
            "Warm temperatures and low rainfall",
            "Weedy hosts near fields",
        ],
        "solutions": [
            "Yellow sticky traps and natural enemies",
            "Avoid unnecessary broad-spectrum sprays",
            "Rotate modes of action when chemicals are needed",
        ],
    },

    # Maize
    "maize ear rot": {
        "symptoms": [
            "Moldy, discolored kernels on ears",
            "Shriveled kernels and musty odor",
            "Possible mycotoxin contamination",
        ],
        "causes": [
            "Fusarium/Gibberella infection in humid conditions",
            "Insect damage predisposing ears to infection",
            "Poor drying and storage practices",
        ],
        "solutions": [
            "Harvest timely and dry grain to safe moisture",
            "Manage ear-feeding insects",
            "Use resistant hybrids and crop rotation",
        ],
    },
    "maize fall armyworm": {
        "symptoms": [
            "Windowpane feeding on young leaves",
            "Shot-holes and frass in whorl",
            "Ragged leaves and damaged ears",
        ],
        "causes": [
            "Spodoptera frugiperda larvae",
            "Continuous maize cultivation",
            "Lack of natural enemies",
        ],
        "solutions": [
            "Scout whorls; handpick egg masses",
            "Biocontrol (Trichogramma, parasitoids)",
            "Apply recommended insecticides at egg hatch if needed",
        ],
    },
    "gray leaf spot": {
        "symptoms": [
            "Rectangular gray lesions parallel to veins",
            "Lesions coalescing, causing blight",
            "Premature senescence and yield loss",
        ],
        "causes": [
            "Cercospora zeae-maydis in warm, humid weather",
            "Conservation of infected residues",
            "Susceptible hybrids",
        ],
        "solutions": [
            "Rotate crops and manage residues",
            "Plant resistant hybrids",
            "Fungicide at VT–R1 if disease pressure is high",
        ],
    },

    # Rice
    "rice blast": {
        "symptoms": [
            "Diamond-shaped lesions with gray centers",
            "Neck/panicle blast leading to blanking",
            "Lodging in severe infections",
        ],
        "causes": [
            "Magnaporthe oryzae under high humidity",
            "Dense canopy and excessive nitrogen",
            "Seed-borne inoculum",
        ],
        "solutions": [
            "Use resistant varieties and balanced N",
            "Improve airflow; avoid prolonged leaf wetness",
            "Apply fungicide at booting if risk is high",
        ],
    },
    "bacterial blight in rice": {
        "symptoms": [
            "Water-soaked leaf streaks turning yellow-brown",
            "Leaf blighting from tips downward",
            "Milky bacterial ooze under humid conditions",
        ],
        "causes": [
            "Xanthomonas oryzae pv. oryzae",
            "Wind-driven rain and irrigation splash",
            "Use of infected seed",
        ],
        "solutions": [
            "Use clean seed and tolerant varieties",
            "Field sanitation and water management",
            "Copper-based bactericides where permitted",
        ],
    },

    # Wheat
    "wheat leaf blight": {
        "symptoms": [
            "Irregular necrotic lesions on leaves",
            "Blighting of leaf tips and margins",
            "Yield reduction with heavy infection",
        ],
        "causes": [
            "Fungal complex favored by humidity",
            "Infected residues left on surface",
            "Continuous wheat cropping",
        ],
        "solutions": [
            "Rotate crops and manage residues",
            "Use resistant/tolerant cultivars",
            "Fungicide based on thresholds and forecast",
        ],
    },
    "wheat yellow rust": {
        "symptoms": [
            "Yellow-orange pustules in stripes on leaves",
            "Chlorosis around pustules",
            "Reduced grain fill",
        ],
        "causes": [
            "Puccinia striiformis spores under cool, moist weather",
            "Airborne spore spread from nearby fields",
            "Susceptible varieties",
        ],
        "solutions": [
            "Deploy resistant varieties",
            "Timely fungicide at early detection",
            "Eliminate volunteer wheat",
        ],
    },
}


def _norm(name: str) -> str:
    """Normalize disease names for matching: lowercase and collapse non-alphanum.

    Example: 'Common_Rust' -> 'common rust', 'Wheat___Yellow_Rust' -> 'wheat yellow rust'
    """
    s = name.lower()
    s = re.sub(r"[^a-z0-9]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


# Optional synonyms to map dataset folder names to canonical entries
SYNONYMS: Dict[str, str] = {
    _norm("Common_Rust"): "common rust",
    _norm("Gray_Leaf_Spot"): "gray leaf spot",
    _norm("Wheat___Yellow_Rust"): "wheat yellow rust",
    _norm("Leaf Curl"): "leaf curl",
    _norm("bacterial_blight in Cotton"): "bacterial blight in cotton",
    _norm("Becterial Blight in Rice"): "bacterial blight in rice",
}


def lookup_disease_details(name: str) -> Dict[str, List[str]]:
    key = _norm(name)
    # map through synonyms to canonical key when possible
    if key in SYNONYMS:
        key = _norm(SYNONYMS[key])
    if key in DISEASE_KNOWLEDGE:
        return DISEASE_KNOWLEDGE[key]
    return DEFAULT_DETAILS


