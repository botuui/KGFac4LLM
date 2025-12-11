from . import get_graph_engine 
from .models import Case, Tag, Component, Related


def init_db():  
    with get_graph_engine() as engine:
        engine.create_models([Case, Tag, Component])
