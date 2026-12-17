"""Keeps private text out of the live site's logs."""

import logging
import re

# When Postgres refuses a row, the error's DETAIL quotes it, which can mean
# manuscript text or titles. A quoted value can run over several lines, so this
# removes everything up to the next chained error, or to the end.
_DATABASE_DETAIL = re.compile(
    r"(?:DETAIL|CONTEXT):.*?"
    r"(?=\n+(?:The above exception was the direct cause of the following exception:"
    r"|During handling of the above exception, another exception occurred:)\n|\Z)",
    re.DOTALL,
)


class PrivateTextFormatter(logging.Formatter):
    """An ordinary log formatter, minus the rows that database errors quote."""

    def format(self, record):
        return _DATABASE_DETAIL.sub("[database detail removed]", super().format(record))
