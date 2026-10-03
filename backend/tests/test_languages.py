from backend.app.languages import PACKS, capabilities


def test_enabled_packs_are_complete_drafts():
    assert set(PACKS) == {'en', 'hi-en'}
    assert PACKS['en']['ui'].keys() == PACKS['hi-en']['ui'].keys()
    assert PACKS['en']['answers'].keys() == PACKS['hi-en']['answers'].keys()
    assert all(v for p in PACKS.values() for v in p['ui'].values())
    assert all(c.ui_review == 'draft' for c in capabilities())
