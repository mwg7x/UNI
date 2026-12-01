# UNI Movie Recommender

<!-- impeccable:product-schema 1 -->

## Platform

web

## Product Purpose

Help a viewer find a film in the verified local catalog through browsing and
plain-English recommendation requests. The user selected movie browsing with
a recommendation chat as the homepage structure.

## Operating Context

Runs locally on Windows with Streamlit, a localhost FastAPI recommendation
service, local Ollama qwen3:4b, and a separate TMDb artwork/metadata service.

## Capabilities and Constraints

Preserve the selected dataset, LightGBM ranker, hard filters, request counts,
ordering, temporary chat preferences and provenance checks. TMDb provides real
film artwork and verified credits; its token stays in private .env. This app
recommends films and does not stream films. The saved list persists on this
computer in a local JSON file; it requires no account or external database.
Chat preferences stay in temporary session state.

## Brand Commitments

The user explicitly requested a Netflix-like movie recommendation interface:
movie browsing first, prominent real posters, cinematic imagery and a dark
visual presentation. Retain the project's UNI name; do not imply Netflix affiliation.

## Evidence on Hand

Verified local catalog and ranking assets; existing chat API; authorized TMDb
poster access. No streaming rights, trailers, subscription plans or match
percentage predictions are supplied.
