# /src/gui/streamlit/routing/router.py

from src.gui.streamlit.screens.sensing.sensing_dependencies import (
    SensingPageDependencies,
)

from src.gui.streamlit.screens.sensing.main_sensing_view import (
    render_sensing_page,
)



def render_router(
        sensing_dependencies: SensingPageDependencies,
) -> None:
    render_sensing_page(
        dependencies=sensing_dependencies,
    )
