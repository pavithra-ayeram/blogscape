from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

# revision identifiers, used by Alembic.
revision = 'c1e3d2c1dc07'
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    # Use SQLAlchemy to inspect the current schema
    bind = op.get_bind()
    inspector = inspect(bind)
    
    # Get the list of columns in the 'blog' table
    columns = [col['name'] for col in inspector.get_columns('blog')]

    # Add the publish_date column only if it doesn't already exist
    if 'publish_date' not in columns:
        with op.batch_alter_table('blog', schema=None) as batch_op:
            batch_op.add_column(sa.Column('publish_date', sa.DateTime(), nullable=True))


def downgrade():
    # Use SQLAlchemy to inspect the current schema
    bind = op.get_bind()
    inspector = inspect(bind)
    
    # Get the list of columns in the 'blog' table
    columns = [col['name'] for col in inspector.get_columns('blog')]

    # Drop the publish_date column only if it exists
    if 'publish_date' in columns:
        with op.batch_alter_table('blog', schema=None) as batch_op:
            batch_op.drop_column('publish_date')
