# cigarette_smoking artifacts

Training writes versioned weights and model cards here. A passing real-data card is activated at model_card.json. Failed candidates remain in versions/. Explicit evaluation mode can load a selected failed candidate.

Installed evaluation versions include `imported-cigarette-v1` (visible cigarette only) and
`imported-cigarette-p2-v2` (cigarette, person, smoke; raw Vape output ignored). Select an
installed version on the Testing page with evaluation mode enabled. Neither import has
been qualified as a production smoking alert model.
