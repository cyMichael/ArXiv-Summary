"""The arxiv category taxonomy, grouped by top-level archive.

Mirrors https://arxiv.org/category_taxonomy so the UI's topic picker offers the
same topics as arxiv itself. Not exhaustive across every physics sub-archive,
but covers the groups researchers pick from most often.
"""

from __future__ import annotations

CATEGORY_GROUPS: list[dict] = [
    {
        "group": "Computer Science",
        "categories": [
            {"code": "cs.AI", "name": "Artificial Intelligence"},
            {"code": "cs.CL", "name": "Computation and Language"},
            {"code": "cs.CC", "name": "Computational Complexity"},
            {"code": "cs.CV", "name": "Computer Vision and Pattern Recognition"},
            {"code": "cs.CR", "name": "Cryptography and Security"},
            {"code": "cs.DS", "name": "Data Structures and Algorithms"},
            {"code": "cs.DB", "name": "Databases"},
            {"code": "cs.DC", "name": "Distributed, Parallel, and Cluster Computing"},
            {"code": "cs.GT", "name": "Computer Science and Game Theory"},
            {"code": "cs.HC", "name": "Human-Computer Interaction"},
            {"code": "cs.IR", "name": "Information Retrieval"},
            {"code": "cs.IT", "name": "Information Theory"},
            {"code": "cs.LG", "name": "Machine Learning"},
            {"code": "cs.MA", "name": "Multiagent Systems"},
            {"code": "cs.NE", "name": "Neural and Evolutionary Computing"},
            {"code": "cs.NI", "name": "Networking and Internet Architecture"},
            {"code": "cs.PL", "name": "Programming Languages"},
            {"code": "cs.RO", "name": "Robotics"},
            {"code": "cs.SE", "name": "Software Engineering"},
            {"code": "cs.SI", "name": "Social and Information Networks"},
            {"code": "cs.SD", "name": "Sound"},
        ],
    },
    {
        "group": "Statistics",
        "categories": [
            {"code": "stat.AP", "name": "Applications"},
            {"code": "stat.CO", "name": "Computation"},
            {"code": "stat.ME", "name": "Methodology"},
            {"code": "stat.ML", "name": "Machine Learning"},
            {"code": "stat.TH", "name": "Statistics Theory"},
        ],
    },
    {
        "group": "Electrical Engineering and Systems Science",
        "categories": [
            {"code": "eess.AS", "name": "Audio and Speech Processing"},
            {"code": "eess.IV", "name": "Image and Video Processing"},
            {"code": "eess.SP", "name": "Signal Processing"},
            {"code": "eess.SY", "name": "Systems and Control"},
        ],
    },
    {
        "group": "Mathematics",
        "categories": [
            {"code": "math.OC", "name": "Optimization and Control"},
            {"code": "math.PR", "name": "Probability"},
            {"code": "math.ST", "name": "Statistics Theory"},
            {"code": "math.NA", "name": "Numerical Analysis"},
            {"code": "math.CO", "name": "Combinatorics"},
            {"code": "math.LO", "name": "Logic"},
        ],
    },
    {
        "group": "Physics",
        "categories": [
            {"code": "physics.comp-ph", "name": "Computational Physics"},
            {"code": "physics.data-an", "name": "Data Analysis, Statistics and Probability"},
            {"code": "physics.soc-ph", "name": "Physics and Society"},
            {"code": "cond-mat.dis-nn", "name": "Disordered Systems and Neural Networks"},
            {"code": "quant-ph", "name": "Quantum Physics"},
        ],
    },
    {
        "group": "Quantitative Biology",
        "categories": [
            {"code": "q-bio.BM", "name": "Biomolecules"},
            {"code": "q-bio.GN", "name": "Genomics"},
            {"code": "q-bio.NC", "name": "Neurons and Cognition"},
            {"code": "q-bio.QM", "name": "Quantitative Methods"},
        ],
    },
    {
        "group": "Quantitative Finance",
        "categories": [
            {"code": "q-fin.CP", "name": "Computational Finance"},
            {"code": "q-fin.PM", "name": "Portfolio Management"},
            {"code": "q-fin.ST", "name": "Statistical Finance"},
            {"code": "q-fin.TR", "name": "Trading and Market Microstructure"},
        ],
    },
    {
        "group": "Economics",
        "categories": [
            {"code": "econ.EM", "name": "Econometrics"},
            {"code": "econ.GN", "name": "General Economics"},
            {"code": "econ.TH", "name": "Theoretical Economics"},
        ],
    },
]

# Flat set of valid codes for validation.
VALID_CODES: set[str] = {
    cat["code"] for grp in CATEGORY_GROUPS for cat in grp["categories"]
}

CODE_TO_NAME: dict[str, str] = {
    cat["code"]: cat["name"] for grp in CATEGORY_GROUPS for cat in grp["categories"]
}
