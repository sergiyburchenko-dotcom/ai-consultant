with open('/tmp/test_head.vrm','rb') as f:
    data=f.read(16)
    print('Magic:', data[:4])
