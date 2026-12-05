def test(run,kit):
    assert run({'text':'없는 물건'},kit)['state']=='completed'
    assert run({'text':'뭐 있어요?'},kit)['state']=='completed'
    assert callable(run)
