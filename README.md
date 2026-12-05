# Berdeng Gubat

Berdeng Gubat is a Django web application that connects donors with reforestation
fundraising campaigns created by organizations and their NGO/LGU partners.

## Core feature: reforestation fundraising

- Organization leaders and admins can create and manage organization listings.
- Organization leaders and admins can create fundraising campaigns for an
  organization, set a PHP fundraising goal and optional deadline, and activate
  or deactivate campaigns.
- Donors can browse active campaigns, see their recorded fundraising progress,
  and save, review, edit, or delete their own donation records.
- Donors see a whole-number tree estimate based on their saved donation records
  (PHP 100 per tree). Organization and admin dashboards show corresponding
  estimates based on donation records for each organization. These estimates
  are not verified planting counts.
- Organization leaders can review donation records for their own organizations.
- Donation records are stored for project tracking; this application does not
  process payments.

## Roles

- **Donor**: browse active campaigns and manage personal donation records.
- **Organization leader**: manage owned organizations, campaigns, and their
  organizations' donation records.
- **Admin**: manage and review organizations, campaigns, and donation records.

## Requirements

- Python installed and available from the command line.
- PostgreSQL database. The application is configured to read its connection
  URI from `DATABASE_URL` (for example, a Supabase PostgreSQL connection URI).

## Setup on a new computer

1. Clone the repository and open a CMD terminal in the project folder (the
   folder containing `manage.py`):

   ```bat
   git clone https://github.com/saintschwaysLAB/BerdengGubat-Gallardo-Eduard-G1.git
   cd BerdengGubat-Gallardo-Eduard-G1
   ```

2. Create and activate a virtual environment:

   ```bat
   py -m venv .venv
   .venv\Scripts\activate.bat
   ```

3. Install dependencies:

   ```bat
   python -m pip install -r requirements.txt
   ```

4. Create the local environment file:

   ```bat
   notepad .env
   ```

   Set a private Django secret, explicitly disable debugging outside local
   development, and add your database connection URI:

   ```env
   DJANGO_SECRET_KEY=replace-with-a-long-random-secret
   DJANGO_DEBUG=False
   DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
   DJANGO_CSRF_TRUSTED_ORIGINS=http://localhost:8000,http://127.0.0.1:8000
   DATABASE_URL=postgresql://USER:PASSWORD@HOST:PORT/DATABASE?sslmode=require
   ```

   Replace the example values with a securely generated secret and the
   connection details and deployed hostnames from your provider. For local
   development only, set `DJANGO_DEBUG=True`. Keep `.env` private; it is
   ignored by Git and must never be committed or shared.

5. Apply database migrations and start the development server:

   ```bat
   python manage.py migrate
   python manage.py runserver
   ```

6. Visit <http://127.0.0.1:8000/> and create an account. Each computer needs its
   own `.venv`; do not copy the virtual environment between computers.

Use the language selector in the header to switch the interface between
English, Filipino, and Bisaya (Cebuano). The site name remains Berdeng Gubat.

## Create an admin account

From the project folder (the folder containing `manage.py`), activate the
virtual environment and create a Django superuser:

```bat
python manage.py migrate
python manage.py createsuperuser
```

`createsuperuser` enables access to Django's `/admin/` site. To also give the
account the **Admin** role in the Berdeng Gubat application, open the Django
shell:

```bat
python manage.py shell
```

At the Python prompt, set the role for the username you created:

```python
from accounts.models import CustomUser
user = CustomUser.objects.get(username="YOUR_USERNAME")
user.role = CustomUser.Role.ADMIN
user.save()
exit()
```

Replace `YOUR_USERNAME` with the account's username. The account can then use
the application's admin dashboard as well as Django's `/admin/` site.

## Tests

Run the Django test suite with:

```bat
python manage.py test
```

The test runner creates a temporary test database. Configure `DATABASE_URL`
with a PostgreSQL connection that permits creating and dropping test databases,
or use a local test-only database URL.

The test suite covers registration, profile security, role-based access,
organization and campaign management, donation validation and ownership, and
custom error pages. Donation entries are tracking records only; the app does
not process payments or currently calculate planted-tree totals.

## Deploy on Render with Supabase

The application expects a PostgreSQL connection URL and Django settings through
environment variables. Never commit production credentials or share them in
chat.

1. Create a Supabase PostgreSQL project. In **Connect**, copy its connection
   URI. Use the direct connection when reachable from Render; otherwise use the
   session pooler. Ensure the URI requires SSL (`sslmode=require`) and
   percent-encode special characters in the database password.
2. Merge the deployment configuration into `develop`, then merge `develop`
   into `main` through the project's pull-request workflow. Create a Render
   **Web Service** connected to this repository with `main` selected as its
   deploy branch.
3. Configure the Render service:

   - Build command: `bash build.sh`
   - Start command:
     `python -m gunicorn BerdengGubat.wsgi:application --bind 0.0.0.0:$PORT`
   - Add environment variables:
     - `DJANGO_SECRET_KEY`: generate a strong private value in Render.
     - `DJANGO_DEBUG`: `False`.
     - `DJANGO_ALLOWED_HOSTS`: the Render hostname, without `https://`.
     - `DJANGO_CSRF_TRUSTED_ORIGINS`: the Render origin, including `https://`.
     - `DATABASE_URL`: the Supabase PostgreSQL URI.

   The build script installs dependencies, collects static files, and applies
   database migrations. Check the build logs for errors before testing the
   public HTTPS URL.

4. Verify static assets load, sign up test donor and organization-leader
   accounts, create an organization and campaign, and record a sample donation.
   Create an admin account with Django's `createsuperuser` command using the
   hosted database; keep its credentials private.
5. Test an invalid URL with `DJANGO_DEBUG=False` to confirm the custom 404 page
   is served. Keep the Render service and Supabase project active through the
   grading period.

Render's free web services sleep after 15 minutes without traffic, and Render's
free PostgreSQL databases expire after 30 days. This project uses Supabase for
PostgreSQL; check Supabase's current free-plan inactivity policy and consider a
paid web-service plan if uninterrupted availability is required.

## Main project files

- `accounts/`: custom user model, registration, login, and profile.
- `dashboard/`: organizations, campaigns, donations, views, and migrations.
- `templates/`: Django pages for account, organization, campaign, and donation
  flows.
<<<<<<< HEAD
- `build.sh`: Render build steps for dependency installation, static files,
  and database migrations.
=======
- `locale/`: Filipino and Bisaya translations for the interface.
>>>>>>> e08476af68ffb197fd4c3d2692b10bc4dd55cfb8
- `requirements.txt`: Python dependencies.
