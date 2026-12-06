from pathlib import Path
from importlib.util import spec_from_file_location,module_from_spec
from alembic import op
revision="0009_g01_unlink_lifecycle"
down_revision="0008_wechat_auth_sessions"
branch_labels=None
depends_on=None
def upgrade():
    kind=op.get_bind().dialect.name
    if kind not in ('sqlite','mysql'):raise RuntimeError('STOP: unsupported dialect')
    p=Path(__file__).resolve().parents[1]/('g01_'+kind+'_implementation.py')
    s=spec_from_file_location('g01_impl_'+kind,p);m=module_from_spec(s);s.loader.exec_module(m);m.upgrade()
def downgrade():raise RuntimeError('STOP: destructive downgrade prohibited')
