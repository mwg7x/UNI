# Course cascade evidence

The selected Option C cascade operates on a full catalog of 87,585 films.
Among 87,358 known runtimes, the sum was 8,034,644 minutes. The mean is
91.973763 minutes, rounded half up to 92. The derived catalog fills 227
gaps, leaves zero runtime nulls, and marks each fill as `runtimeImputed`.
The original catalog audit found zero differences after reversing the
estimates. The saved [catalog audit](evidence/cascade_catalog.json)
records the input and output digests.

Stage one keeps released, unwatched movies that satisfy the viewer's typed
filters. Estimated runtimes require opt-in for a duration filter. Stage two
uses TF-IDF cosine similarity over title, genres, director and cast. Earlier
ratings contribute signed taste weights; otherwise it uses prior positive
training counts.

The previously completed retrospective test on 1,957 evaluable users found
Recall@10 0.024781, Hit Rate@10 0.122126 and NDCG@10 0.024435. This is a
general unfiltered top-ten test, not a claim of conversational accuracy.
The old comparison model and its output files were removed from the active
tree by the user's cascade-only cleanup request.
