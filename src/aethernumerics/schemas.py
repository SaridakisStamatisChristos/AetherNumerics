from .core import Problem,Result,INPUTS
from .experiments import ExperimentPlan
from .sdk import REGISTRY

def schema_for(kind):
    from .arrays import ArrayRef
    from .publishing import PublicationPlan
    from .exchange import ExchangeManifest
    model={"problem":Problem,"result":Result,"experiment":ExperimentPlan,"array":ArrayRef,"publication":PublicationPlan,"exchange":ExchangeManifest}[kind]
    s=model.model_json_schema(by_alias=True)
    if kind=="problem":
        s["$defs"]["Method"]["properties"]["options"]["maxProperties"]=0
        s["allOf"]=[]
        for k,cls in INPUTS.items():
            methods=sorted(m for x,m in REGISTRY if x==k)
            s["allOf"].append({"if":{"properties":{"kind":{"const":k}},"required":["kind"]},
                "then":{"properties":{"inputs":{"$ref":"#/$defs/"+cls.__name__},
                                      "method":{"properties":{"id":{"enum":methods}}}}}})
        s["$comment"]="Runtime additionally enforces shape relationships, exact binary64 integer policy, domain and method-specific numerical constraints."
    return s
