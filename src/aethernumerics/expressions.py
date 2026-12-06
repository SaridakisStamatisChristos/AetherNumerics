"""Closed expression interpreter; no dynamic Python execution."""
import ast
import math
import operator
from .core import Stop
import numpy as np

FUN={"sin":math.sin,"cos":math.cos,"tan":math.tan,"exp":math.exp,"log":math.log,"sqrt":math.sqrt,"abs":abs}
OPS={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv,ast.Pow:operator.pow}
UNARY={ast.UAdd:operator.pos,ast.USub:operator.neg}

def compile_expression(spec,counter=None):
    if (set(spec.variables)|set(spec.parameters)) & set(FUN):
        raise ValueError("reserved function name")
    if spec.expr.startswith("trusted_") and spec.expr in spec.parameters:
        if counter is None or spec.expr not in getattr(counter,"callbacks",{}):
            raise ValueError("opaque callable requires trusted in-process SDK")
        callback=counter.callbacks[spec.expr]
        def trusted(*values):
            if len(values)!=len(spec.variables):raise ValueError("callback arity mismatch")
            counter.check(evaluations=1)
            try:
                args=tuple(float(v) for v in values)
                if not all(math.isfinite(v) for v in args):raise ValueError("nonfinite callback arguments")
                v=callback(*args)
                if isinstance(v,(bool,np.bool_)) or not isinstance(v,(int,float,np.integer,np.floating)) or not math.isfinite(v):
                    raise ValueError("callback must return a finite real scalar")
                return float(v)
            except Stop:raise
            except Exception as exc:raise Stop("invalid_domain",f"trusted callback: {type(exc).__name__}; arguments={values}") from exc
        return trusted
    try:tree=ast.parse(spec.expr,mode="eval")
    except (SyntaxError,RecursionError) as exc:raise ValueError("invalid expression syntax") from exc
    if sum(1 for _ in ast.walk(tree))>128:
        raise ValueError("expression node limit")
    names=set(spec.variables)|set(spec.parameters)
    def inspect(node,depth=0):
        if depth>16:
            raise ValueError("expression depth limit")
        if isinstance(node,ast.Constant) and type(node.value) in (float,int):
            if abs(node.value)>1e100 or not math.isfinite(node.value):
                raise ValueError("constant limit")
        elif isinstance(node,ast.Name) and node.id in names:
            return
        elif isinstance(node,ast.BinOp) and type(node.op) in OPS:
            if isinstance(node.op,ast.Pow) and isinstance(node.right,ast.Constant) and type(node.right.value) in (int,float) and abs(node.right.value)>128:
                raise ValueError("exponent limit")
            inspect(node.left,depth+1);inspect(node.right,depth+1)
        elif isinstance(node,ast.UnaryOp) and type(node.op) in UNARY:
            inspect(node.operand,depth+1)
        elif isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id in FUN and len(node.args)==1 and not node.keywords:
            inspect(node.args[0],depth+1)
        else:
            raise ValueError("unsupported expression syntax")
    inspect(tree.body)
    def run(node,env):
        if isinstance(node,ast.Constant): v=float(node.value)
        elif isinstance(node,ast.Name): v=env[node.id]
        elif isinstance(node,ast.UnaryOp): v=UNARY[type(node.op)](run(node.operand,env))
        elif isinstance(node,ast.Call): v=FUN[node.func.id](run(node.args[0],env))
        else:
            a,b=run(node.left,env),run(node.right,env)
            if isinstance(node.op,ast.Pow) and abs(b)>128:
                raise ValueError("exponent limit")
            v=OPS[type(node.op)](a,b)
        if isinstance(v,complex) or not math.isfinite(v):
            raise ValueError("nonfinite or complex operation")
        return v
    def evaluate(*values):
        if len(values)!=len(spec.variables):
            raise ValueError("expression arity mismatch")
        if counter: counter.check(evaluations=1)
        env=dict(spec.parameters)|dict(zip(spec.variables,map(float,values)))
        try:
            if not all(math.isfinite(v) for v in env.values()):raise ValueError("nonfinite arguments")
            return run(tree.body,env)
        except (ValueError,ArithmeticError) as exc:
            raise Stop("invalid_domain",f"{exc}; arguments={values}") from exc
    return evaluate


def evaluate_samples(spec,values,*,counter=None):
    """Vector of scalar observations; invalid samples get a mask and reason."""
    a=np.asarray(values)
    if a.dtype.kind not in "fiu" or a.ndim!=1 or a.size>100000 or len(spec.variables)!=1:raise ValueError("finite real 1D sample array required")
    if not np.all(np.isfinite(a)):raise ValueError("nonfinite samples")
    if counter:counter.check(memory=a.size*64)
    f=compile_expression(spec,counter);out=[];valid=[];reasons=[]
    for x in a:
        try:out.append(f(x));valid.append(True);reasons.append(None)
        except Stop as exc:
            if exc.status!="invalid_domain":raise
            out.append(None);valid.append(False);reasons.append(str(exc))
    return {"values":out,"validity":valid,"reasons":reasons}
