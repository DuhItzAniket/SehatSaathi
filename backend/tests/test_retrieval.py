from unittest.mock import Mock
from backend.app.retrieval import Retriever, fuse_ranks, tokens
from backend.tests.test_knowledge import fixture_record, fixture_policy, TODAY


def test_filter_runs_before_any_ranker():
    allowed = fixture_record()
    wrong_scope = fixture_record()
    wrong_scope.id = 'synthetic-other'
    wrong_scope.jurisdictions = ['OTHER']
    wrong_scope.review.content_digest = wrong_scope.digest()
    unreviewed = fixture_record()
    unreviewed.id = 'synthetic-unreviewed'
    unreviewed.review = None
    ranker = Mock(return_value=[wrong_scope.id,allowed.id])
    results = Retriever([allowed,wrong_scope,unreviewed],fixture_policy(),[ranker]).search('test',jurisdiction='IN',language='en',kind='health',today=TODAY)
    assert ranker.call_args.args[1] == (allowed,)
    assert [r.record.id for r in results] == [allowed.id]
    assert results[0].content_digest == allowed.digest()


def test_empty_corpus_and_no_overlap_have_no_results():
    record = fixture_record()
    retriever = Retriever([record],fixture_policy())
    assert not retriever.search('unrelatedword',jurisdiction='IN',language='en',kind='health',today=TODAY)
    assert not retriever.search('test',jurisdiction='IN',language='hi-en',kind='health',today=TODAY)
    assert retriever.search('test',jurisdiction='IN',language='en',kind='health',today=TODAY)


def test_rank_fusion_ignores_unknown_and_repeated_ids():
    result = fuse_ranks([['x','a','a','b'],['b','a']],{'a','b'})
    assert result[0][1] == result[1][1]
    assert tokens('No fever 2 days, bukhar nahi') >= {'no','nahi','2'}
