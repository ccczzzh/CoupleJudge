"""Single-worker supervised Uvicorn deployment candidate; no schema migration."""
import argparse
import os
import signal
import sys
from app.services.g01_send_supervisor_candidate import installed, supervise


def serve(host, port):
    if not installed():
        raise RuntimeError('Supervisor required')
    import uvicorn
    # No reload, multiworker manager, proxy trust or websocket transport.
    uvicorn.run('app.main:app', host=host, port=port, workers=1, reload=False,
                proxy_headers=False, lifespan='on', ws='none', access_log=False,
                log_level='warning', timeout_graceful_shutdown=2)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--candidate-loopback', action='store_true')
    parser.add_argument('--port', type=int, default=8000)
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error('Invalid port')
    from sqlalchemy.engine import make_url
    url = os.getenv('COUPLEJUDGE_DATABASE_URL','')
    if args.candidate_loopback:
        if url:
            u = make_url(url)
            if u.drivername != 'mysql+pymysql' or u.host != '127.0.0.1' or u.database != 'btwn_b4_synthetic':
                parser.error('Only owned synthetic loopback MySQL allowed')
        host = '127.0.0.1'
    else:
        if sys.platform != 'linux':
            parser.error('Deployment candidate requires Linux containment')
        if not url or make_url(url).drivername != 'mysql+pymysql':
            parser.error('Explicit MySQL configuration required')
        host = '0.0.0.0'
    # Parent owns worker and kills/joins it on a service stop. No automatic restart.
    def stop(signum, frame):
        raise SystemExit(128 + signum)
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    result = supervise(serve, (host,args.port), lifetime=None,
                       on_start=lambda pid:print('SUPERVISED_WORKER_PID:',pid,flush=True))
    print('SUPERVISOR_EXIT:',result['reason'],flush=True)
    return 0 if result['reason']=='child_exit' else 70


if __name__ == '__main__':
    raise SystemExit(main())
