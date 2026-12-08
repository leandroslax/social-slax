from alembic import context

from app.db import Base, engine
from app import models  # noqa: F401
from app.intelligence import models as intelligence_models  # noqa: F401
from app.studio import models as studio_models  # noqa: F401
from app.audiovisual import models as audiovisual_models  # noqa: F401
from app.professional import models as professional_models  # noqa: F401
from app.platform import models as platform_models  # noqa: F401
from app.instagram import models as instagram_models  # noqa: F401
from app.editorial import models as editorial_models  # noqa: F401
from app.production35 import models as production35_models  # noqa: F401


from app.automation37 import models as automation37_models  # noqa: F401
from app.videoapi import models as videoapi_models  # noqa: F401
from app.social import models as social_models  # noqa: F401
from app.youtube import models as youtube_models  # noqa: F401
from app.viral47 import models as viral47_models  # noqa: F401
from app.ai import models as ai_models  # noqa: F401
from app.agents import models as agents_models  # noqa: F401
from app.longcuts import models as longcuts_models  # noqa: F401
from app.reshare48 import models as reshare48_models  # noqa: F401

from app.accounts18 import models as account18_models  # noqa: F401

from app.editorialpro import models as editorialpro_models  # noqa: F401

from app.editorchat import models as editorchat_models  # noqa: F401

with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata, compare_type=True)
    with context.begin_transaction():
        context.run_migrations()
