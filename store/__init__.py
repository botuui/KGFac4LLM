from .orm.neo4jorm import Neo4jEngine, BaseEdgeModel, BaseNodeModel
from .orm.chromaorm import ChromaDatabase, BaseVectorModel

from config import settings


### ===========  图引擎  ===========
def get_graph_engine():
    return Neo4jEngine(settings.NEO4J_URI, settings.NEO4J_USER, settings.NEO4J_PASSWORD, verbose=False)


### ===========  向量数据库  ===========
def get_vector_database():
    return ChromaDatabase(settings.CHROMADB_LOCAL_PATH)



engine = get_graph_engine()
vectordb = get_vector_database()


class BaseGraghNodeModel(BaseNodeModel):

    class Meta:
        graph_engine = engine


class BaseGraghEdgeModel(BaseEdgeModel):

    class Meta:
        graph_engine = engine


class VectorModel(BaseVectorModel):

    class Meta:
        database = vectordb