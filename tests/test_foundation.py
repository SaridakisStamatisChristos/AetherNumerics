import math
import pytest
from aethernumerics.core import Expression,number,Counter,Budget,Stop
from aethernumerics.expressions import compile_expression

@pytest.mark.parametrize("bad",[True,False,float("nan"),float("inf"),2**53+1,"3"])
def test_number(bad):
    with pytest.raises(ValueError):number(bad)

@pytest.mark.parametrize("expr",["x.__class__","__import__('os')","[x]","x[0]","lambda: 1","foo(x)"])
def test_closed_grammar(expr):
    with pytest.raises(ValueError):compile_expression(Expression(expr=expr))

def test_polynomial():
    f=compile_expression(Expression(expr="x*x-2*x+1"))
    for i in range(-50,50):
        x=i/7
        assert math.isclose(f(x),x*x-2*x+1,abs_tol=1e-14)

def test_budget():
    c=Counter(Budget(max_evaluations=1))
    f=compile_expression(Expression(expr="x"),c)
    assert f(3)==3
    with pytest.raises(Stop):f(4)
