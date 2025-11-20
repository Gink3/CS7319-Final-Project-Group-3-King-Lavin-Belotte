# app.py

from argparse import ArgumentParser
from data_app.data_app import DataApp


def parse_args():
    parser = ArgumentParser()
    parser.add_argument('--database_file', default='data.db')
    parser.add_argument('--schema_file', default='data/database/db_schema.sql')
    parser.add_argument('--reinit', action='store_true')
    return parser.parse_args()


if __name__ == "__main__":
    opts = parse_args()

    app = DataApp(
        database_file=opts.database_file,
        schema_file=opts.schema_file,
        reinit=opts.reinit
    )

    app.start()
