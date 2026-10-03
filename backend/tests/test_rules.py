"""All thresholds and fields below are synthetic, not real scheme criteria."""
import pytest
from backend.app.rules import Fact, Truth, evaluate, parse_rule


def leaf():
    return {'op':'gte','field':'example_years','value':18,'unit':'years'}


@pytest.mark.parametrize('value,expected',[(17,Truth.FALSE),(18,Truth.TRUE),(19,Truth.TRUE)])
def test_inclusive_boundary(value,expected):
    assert evaluate(parse_rule(leaf()), {'example_years':Fact(value=value,unit='years')}).truth == expected


@pytest.mark.parametrize('facts',[{}, {'example_years':Fact(value=18,unit='months')}, {'example_years':Fact(value='18')}, {'example_years':Fact(value=True)}])
def test_missing_wrong_type_or_unit_is_unknown(facts):
    result = evaluate(parse_rule(leaf()), facts)
    assert result.truth == Truth.UNKNOWN and result.missing == ('example_years',)


def test_boolean_three_valued_logic():
    false_leaf = {'op':'eq','field':'example_flag','value':True}
    unknown = leaf()
    facts = {'example_flag':Fact(value=False)}
    assert evaluate(parse_rule({'op':'all','children':[false_leaf,unknown]}),facts).truth == Truth.FALSE
    assert evaluate(parse_rule({'op':'any','children':[false_leaf,unknown]}),facts).truth == Truth.UNKNOWN
    assert evaluate(parse_rule({'op':'not','children':[unknown]}),facts).truth == Truth.UNKNOWN
    facts['example_flag'] = Fact(value=True)
    assert evaluate(parse_rule({'op':'any','children':[false_leaf,unknown]}),facts).truth == Truth.TRUE


@pytest.mark.parametrize('raw',[{'op':'eval','value':'1+1'},{'op':'all','children':[]},{'op':'gte','field':'amount','value':True},{'op':'in','field':'a','value':[True,1]},{'op':'eq','field':'amount','value':100}])
def test_invalid_rules_rejected(raw):
    with pytest.raises(ValueError): parse_rule(raw)


def test_membership_and_depth_bound():
    rule = parse_rule({'op':'in','field':'example_area','value':['A','B']})
    assert evaluate(rule, {'example_area':Fact(value='B')}).truth == Truth.TRUE
    raw = leaf()
    for _ in range(13): raw = {'op':'not','children':[raw]}
    with pytest.raises(ValueError): parse_rule(raw)
