#!/usr/bin/env python3

# Copyright (C) 2023-2026  The Software Heritage developers
# See the AUTHORS file at the top-level directory of this distribution
# License: GNU General Public License version 3, or any later version
# See top-level LICENSE file for more information

from getpass import getpass
from typing import Optional

import click
import keycloak


def _get_keycloak_admin(ctx: click.Context) -> keycloak.KeycloakAdmin:
    return ctx.obj["keycloak_admin"]


@click.group()
@click.option(
    "--keycloak-server-url",
    default="https://auth.softwareheritage.org/auth/",
    show_default=True,
    help="Keycloak server URL",
)
@click.option(
    "--realm-name",
    default="SoftwareHeritage",
    show_default=True,
    help="Name of the realm to count registered users",
)
@click.option(
    "--admin-username",
    help="Username for an user with administration rights on the realm",
    required=True,
)
@click.option(
    "--admin-password",
    help="Password for the user with administration rights on the realm",
    required=False,
)
@click.pass_context
def keycloak_utils(
    ctx: click.Context,
    keycloak_server_url: str,
    realm_name: str,
    admin_username: str,
    admin_password: Optional[str],
):
    if admin_password is None:
        admin_password = getpass()

    keycloak_admin = keycloak.KeycloakAdmin(
        server_url=keycloak_server_url,
        username=admin_username,
        password=admin_password,
        realm_name=realm_name,
    )

    ctx.ensure_object(dict)
    ctx.obj["keycloak_admin"] = keycloak_admin


@keycloak_utils.command(name="count-users")
@click.pass_context
def count_users(ctx: click.Context):
    """Count the users registered in Keycloak realm."""
    keycloak_admin = _get_keycloak_admin(ctx)
    realm_name = keycloak_admin.connection.realm_name
    assert realm_name
    keycloak_server_url = keycloak_admin.connection.server_url

    users = keycloak_admin.get_users()

    click.echo(
        f"{len(users)} registered in realm {realm_name} for keycloak instance "
        f"located at {keycloak_server_url}"
    )


@keycloak_utils.command(name="ensure-default-realm-roles")
@click.pass_context
def ensure_default_realm_roles(ctx: click.Context):
    """Ensure default realm roles are set for all users.

    Keycloak defines a composite realm role named 'default-roles-<realm_name>'
    allowing to set a list of default realm and client roles to all users
    through composite role inheritance.

    This command ensures all users have the 'default-roles-<realm_name>' set
    so default realm and client roles to apply can be easily managed using
    the Keycloak Admin UI.
    """
    keycloak_admin = _get_keycloak_admin(ctx)
    realm_name = keycloak_admin.connection.realm_name
    assert realm_name

    default_realm_role_name = f"default-roles-{realm_name.lower()}"
    default_realm_role = keycloak_admin.get_realm_role(default_realm_role_name)

    for user in keycloak_admin.get_users():
        realm_roles = keycloak_admin.get_realm_roles_of_user(user["id"])
        realm_role_names = [role["name"] for role in realm_roles]
        if default_realm_role_name not in realm_role_names:
            click.echo(
                f"Default realm roles for user {user['username']} were missing, adding them"
            )
            realm_roles.append(default_realm_role)
            keycloak_admin.assign_realm_roles(user["id"], realm_roles)


if __name__ == "__main__":
    keycloak_utils()
