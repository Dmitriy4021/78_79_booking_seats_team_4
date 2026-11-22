# Postman tests

API tests that run against a live server: one shared setup collection, plus one collection per feature.

```text
postman/
├── collections/
│   ├── setup.postman_collection.json     Shared Setup collection: Run it first
│   ├── media.postman_collection.json     Collection for Media feature
│   └── <feature>.postman_collection.json Collection for any other feature
├── environments/
│   └── local.postman_environment.json    Environment variables
├── media_files/                          Images the media tests upload (need to be generated)
└── scripts/
    ├── make_media_files.py               Creates media_files/
    └── run.py                            Runs the collections from the command line
```

## 1st time setup: the admin account dilemma

The Postman tests need an already existing admin account in the database (there is no way to create it via API).
More precisely, the environment (`local.postman_environment.json`) expects this admin account to exist:

- E-mail: `admin@example.com`
- Password: `change-me`

Luckily, we implemented a feature to create `first_admin` on the app startup. So put this into your local `infra/.env` to match the Postman environment:

```env
FIRST_ADMIN_EMAIL=admin@example.com
FIRST_ADMIN_PASSWORD=change-me
```

## Running the tests

You need a running server (`docker compose -f infra/docker-compose.yaml up --build` from the repository root) and the admin account above.

### In the Postman app

1. **Import**
   - all existing collections from `collections/`.
   - the environment from `environments/`.
2. Select the **Cafe seat booking API - local** environment (top right).
3. Run the **Setup** collection (right-click → **Run collection**). It saves the auth tokens into the environment variables.
4. Run any other feature collection(-s). However, some collections need extra actions before running them (e.g. see *Media collection notes* below).

#### Media collection notes

Since media tests involve files - there are extra steps needed before running **Media** collection:

1. **Settings → General → Working directory**: choose this `postman/` folder, so that file uploads are found.
2. Generate the upload files: `uv run python postman/scripts/make_media_files.py`.

### From the command line

Needs Node.js; uses [Newman](https://www.npmjs.com/package/newman). From the repository root:

```bash
uv run python postman/scripts/run.py            # setup + all feature collections
make postman                                    # a shortcut for above
uv run python postman/scripts/run.py media      # setup + only media
```

### In CI

GitHub Actions (`.github/workflows/postman_tests.yml`) starts the server in Docker and runs all the collections on every pull request and every push to `develop` so that's cool.

## Adding tests for a feature

1. Create a new collection named after the feature, export it and save it as
   `collections/<feature>.postman_collection.json`. To avoid merge-conflict headaches, don't add requests to another feature's collection.
2. The setup collection logs in/creates users so don't create them yourself - just use what the scripts save in the environment.

   | Variable |
   | --- |
   | `{{admin_token}}`, `{{manager_token}}`, `{{user_token}}` |
   | `{{manager_id}}`, `{{user_id}}` |
   | `{{manager_email}}`, `{{user_email}}` |

   You can use `{{***_token}}` for **Authorization → Bearer Token**.
