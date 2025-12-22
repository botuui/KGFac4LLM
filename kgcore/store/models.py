from . import BaseGraghEdgeModel, BaseGraghNodeModel, VectorModel
from .orm.neo4jorm import Field as GraphField
from .orm.chromaorm import Field as VectorField
from ..utils.chroma_utils import SiliconFlowEmbeddingFunction

class Tag(BaseGraghNodeModel):
    tag_id = GraphField(primary_key=True)
    name = GraphField()
    desc = GraphField(default="")
    category = GraphField(default="")

    class Meta:
        category_name = "Tag"


class Case(BaseGraghNodeModel):
    case_id = GraphField(primary_key=True)
    name = GraphField()
    desc = GraphField(default="")
    doc_id = GraphField()
    code = GraphField()
    category = GraphField()

    class Meta:
        category_name = "Case"


class Component(BaseGraghNodeModel):
    component_id = GraphField(primary_key=True)
    name = GraphField()
    desc = GraphField(default="")
    doc_id = GraphField()
    propertys = GraphField()
    category = GraphField()
    ver = GraphField()

    class Meta:
        category_name = "Component"


class Related(BaseGraghEdgeModel):
    update_at = GraphField()

    class Meta:
        category_name = "Related"


class Chunk(VectorModel):
    chunk_id = VectorField(primary_key=True)
    doc_id = VectorField()
    project_id = VectorField()
    category = VectorField()
    deleted = VectorField()


    class Meta:
        collection_name = "Chunk"
        embedding_function = SiliconFlowEmbeddingFunction()

