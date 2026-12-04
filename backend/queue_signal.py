import os,time
def connection():
    if not os.getenv("AKA_REDIS_URL"):return None
    import redis
    return redis.Redis.from_url(os.environ["AKA_REDIS_URL"],socket_connect_timeout=2,socket_timeout=5)
def notify():
    try:
        r=connection()
        if r:r.lpush("aka:work","wake");r.ltrim("aka:work",0,99)
    except Exception:pass # PostgreSQL remains authoritative; polling recovers lost signals.
def wait():
    try:
        r=connection()
        if r:r.brpop("aka:work",timeout=2);return
    except Exception:pass
    time.sleep(2)
