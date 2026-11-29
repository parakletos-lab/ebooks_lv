#!/usr/bin/env python3
"""Initialize QA settings through the same Calibre-Web APIs as startup."""

from cps import cli_param, config, config_sql, ub

from app.services.calibre_defaults_service import apply_ebookslv_default_settings
from entrypoint.seed_library import ensure_mz_price_column


def main() -> None:
    ensure_mz_price_column()
    cli_param.init()
    ub.init_db(cli_param.settings_path)
    key, error = config_sql.get_encryption_key("/app/config")
    if error:
        raise RuntimeError(error)

    config_sql.load_configuration(ub.session, key)
    config.init_config(ub.session, key, cli_param)
    if not config.db_configured:
        config.config_calibre_dir = "/app/library"
        apply_ebookslv_default_settings()
    ub.session.close()


if __name__ == "__main__":
    main()
