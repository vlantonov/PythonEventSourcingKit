# Vendored C4-PlantUML macros

These `.puml` files are a vendored copy of the
[C4-PlantUML](https://github.com/plantuml-stdlib/C4-PlantUML) standard library
(`C4.puml`, `C4_Context.puml`, `C4_Container.puml`, `C4_Component.puml`).

They are bundled here so the **C4 Component Diagram** on the Doxygen main page
([`../mainpage.dox`](../mainpage.dox)) renders offline and reproducibly, without
pulling the macros from GitHub via a network `!include` at build time. The
`Doxyfile` points PlantUML at this directory through `PLANTUML_INCLUDE_PATH`.

## License / attribution

C4-PlantUML is distributed under the **MIT License**.
Copyright © the C4-PlantUML authors (plantuml-stdlib).
See <https://github.com/plantuml-stdlib/C4-PlantUML/blob/master/LICENSE>.

## Updating

To refresh these macros, re-download the four files from the upstream `master`
branch and re-run `doxygen Doxyfile` to confirm the C4 diagram still renders
(requires a PlantUML jar v1.2022+ via `PLANTUML_JAR_PATH`).
