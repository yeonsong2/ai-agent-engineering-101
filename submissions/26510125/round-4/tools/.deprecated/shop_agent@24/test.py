def test(run,kit):
 r=run({'text':'없는품목 xyz'},kit)
 assert 'reply' in r
