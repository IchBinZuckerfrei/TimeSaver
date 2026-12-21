"""EvolutionaryScale - now part of the Chan Zuckerberg Biohub (evolutionaryscale.ai links to
biohub.org/careers; its own Greenhouse board is gone). Reads Biohub's Greenhouse board (biohub) and
keeps the AI Research / AI Engineering departments, the former EvolutionaryScale team (ESM).
Watch list."""
from scraper.boards import greenhouse, roles

ORG = "EvolutionaryScale"


def fetch():
    return roles(ORG, [j for j in greenhouse(ORG, "biohub") if j["unit"].startswith("AI ")])
