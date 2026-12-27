#!/usr/bin/env python3
"""Exact scalar numerical regression audit from supplied normalized JSON."""
import argparse
from decimal import Decimal, InvalidOperation
from fractions import Fraction
import json
import os
import re
import stat
import sys

MAX_BYTES=1_000_000
MAX_RECORDS=5_000
KEY=re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.:\[\]-]{0,127}\Z")


class Invalid(ValueError):
    pass


def object_pairs(items):
    obj={}
    for key,value in items:
        if key in obj:
            raise Invalid("duplicate JSON object key")
        obj[key]=value
    return obj


def number(raw):
    if len(raw)>100:
        raise Invalid("numeric token too long")
    decimal=Decimal(raw)
    if not decimal.is_finite() or abs(decimal.as_tuple().exponent)>300:
        raise Invalid("nonfinite number or exponent outside limit")
    return Fraction(decimal)


def integer(raw):
    if len(raw)>100:
        raise Invalid("numeric token too long")
    return int(raw)


def rational(value):
    if type(value) is int or isinstance(value,Fraction):
        return Fraction(value)
    raise Invalid("value or threshold must be a finite JSON number")


def nonfinite(_):
    raise Invalid("nonfinite numeric token")


def load(path):
    fd=os.open(path,os.O_RDONLY|getattr(os,"O_NONBLOCK",0))
    with os.fdopen(fd,"rb") as f:
        if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):
            raise Invalid("expected regular file")
        raw=f.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:
        raise Invalid("input exceeds byte limit")
    return json.loads(raw.decode("utf-8"),object_pairs_hook=object_pairs,parse_int=integer,
                      parse_float=number,parse_constant=nonfinite)


def inventory(records,expected):
    if not isinstance(records,list) or not (1 if expected else 0)<=len(records)<=MAX_RECORDS:
        raise Invalid("invalid inventory size or type")
    required={"key","value"}|({"absolute_tolerance","relative_tolerance"} if expected else set())
    by_key={}
    for record in records:
        if not isinstance(record,dict) or set(record)!=required:
            raise Invalid("unexpected or missing record fields")
        key=record["key"]
        if not isinstance(key,str) or KEY.fullmatch(key) is None:
            raise Invalid("invalid key label")
        if key in by_key:
            raise Invalid("duplicate measurement key")
        value=rational(record["value"])
        if expected:
            atol,rtol=rational(record["absolute_tolerance"]),rational(record["relative_tolerance"])
            if atol<0 or rtol<0:
                raise Invalid("tolerances must be finite nonnegative JSON numbers")
            by_key[key]=(value,atol,rtol)
        else:
            by_key[key]=value
    return by_key


def audit(doc,comparable):
    if not isinstance(doc,dict) or set(doc)!={"schema_version","expected","observed"}:
        raise Invalid("unexpected or missing document fields")
    if type(doc["schema_version"]) is not int or doc["schema_version"]!=1:
        raise Invalid("unsupported schema version")
    expected=inventory(doc["expected"],True)
    observed=inventory(doc["observed"],False)
    if not comparable:
        return {"classification":"not_comparable","expected_count":len(expected),"observed_count":len(observed)},3
    missing=sorted(expected.keys()-observed.keys())
    extra=sorted(observed.keys()-expected.keys())
    comparisons=[]
    failures=0
    for key in sorted(expected.keys()&observed.keys()):
        ref,atol,rtol=expected[key]
        got=observed[key]
        err=abs(got-ref)
        limit=atol+rtol*abs(ref)
        passed=err<=limit
        failures+=not passed
        comparisons.append({"key":key,"expected":str(ref),"observed":str(got),
                            "absolute_tolerance":str(atol),"relative_tolerance":str(rtol),
                            "absolute_error":str(err),"allowed_error":str(limit),
                            "classification":"pass" if passed else "fail"})
    code=int(bool(missing or extra or failures))
    return {"classification":"regression_or_incomplete" if code else "within_thresholds",
            "expected_count":len(expected),"observed_count":len(observed),
            "compared_count":len(comparisons),"pass_count":len(comparisons)-failures,
            "fail_count":failures,"missing_keys":missing,"unexpected_keys":extra,
            "comparisons":comparisons,
            "limitation":"Exact declared threshold comparison only; no measurement or tolerance validity claim."},code


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("evidence")
    p.add_argument("--comparable",action="store_true",help="declare matched quantities/units/conditions and accepted thresholds")
    args=p.parse_args()
    try:
        report,code=audit(load(args.evidence),args.comparable)
    except Invalid as exc:
        report,code={"classification":"invalid_input","reason":str(exc)},2
    except (OSError,UnicodeError,ValueError,InvalidOperation,RecursionError):
        report,code={"classification":"invalid_input","reason":"cannot read bounded numeric JSON"},2
    print(json.dumps(report,sort_keys=True,indent=2,ensure_ascii=True))
    return code


if __name__=="__main__":
    sys.exit(main())
