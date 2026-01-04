#!/usr/bin/env python
"""
Quick setup script for Zoho QOS Platform
"""
import os
import sys
import subprocess
from pathlib import Path


def run_command(cmd, description):
    """Run a shell command and handle errors."""
    print(f"\n{'='*60}")
    print(f"📋 {description}")
    print(f"{'='*60}")
    
    try:
        result = subprocess.run(
            cmd,
            shell=True,
            check=True,
            capture_output=True,
            text=True
        )
        print(result.stdout)
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Error: {e}")
        print(e.stderr)
        return False


def main():
    """Main setup function."""
    print("""
    ╔══════════════════════════════════════════════════════════╗
    ║   Zoho QOS Platform - Quick Setup Script                ║
    ║   Enterprise Support Operations Intelligence            ║
    ╚══════════════════════════════════════════════════════════╝
    """)
    
    # Check if .env exists
    env_file = Path('.env')
    if not env_file.exists():
        print("\n⚠️  .env file not found!")
        print("📝 Creating .env from .env.example...")
        
        if Path('.env.example').exists():
            import shutil
            shutil.copy('.env.example', '.env')
            print("✅ .env file created")
            print("\n⚠️  IMPORTANT: Edit .env file with your Zoho credentials before continuing!")
            
            response = input("\nHave you configured .env? (y/n): ")
            if response.lower() != 'y':
                print("❌ Setup cancelled. Please configure .env and run again.")
                sys.exit(1)
        else:
            print("❌ .env.example not found!")
            sys.exit(1)
    
    # Create logs directory
    logs_dir = Path('logs')
    if not logs_dir.exists():
        logs_dir.mkdir()
        print("✅ Created logs directory")
    
    # Install dependencies
    if not run_command(
        "pip install -r requirements.txt",
        "Installing Python dependencies"
    ):
        print("❌ Failed to install dependencies")
        sys.exit(1)
    
    # Run migrations
    if not run_command(
        "python manage.py makemigrations",
        "Creating database migrations"
    ):
        print("⚠️  Migration creation had issues, but continuing...")
    
    if not run_command(
        "python manage.py migrate",
        "Applying database migrations"
    ):
        print("❌ Failed to apply migrations")
        sys.exit(1)
    
    # Create superuser
    print("\n" + "="*60)
    print("👤 Create Django superuser")
    print("="*60)
    
    create_superuser = input("\nCreate superuser now? (y/n): ")
    if create_superuser.lower() == 'y':
        os.system("python manage.py createsuperuser")
    
    # Collect static files
    run_command(
        "python manage.py collectstatic --noinput",
        "Collecting static files"
    )
    
    # Success message
    print("""
    ╔══════════════════════════════════════════════════════════╗
    ║              ✅ Setup Complete!                          ║
    ╚══════════════════════════════════════════════════════════╝
    
    📋 Next Steps:
    
    1. Start Redis (in separate terminal):
       redis-server
    
    2. Start Django development server (in separate terminal):
       python manage.py runserver
    
    3. Start Celery worker (in separate terminal):
       celery -A core worker -l info
    
    4. Start Celery beat scheduler (in separate terminal):
       celery -A core beat -l info
    
    5. Authenticate with Zoho:
       Visit: http://localhost:8000/api/zoho/oauth/authorize/
    
    6. Access admin panel:
       Visit: http://localhost:8000/admin/
    
    7. Test manager dashboard:
       curl http://localhost:8000/api/dashboard/manager/overview/
    
    📚 Documentation:
    - README.md - Overview and quick start
    - API_DOCS.md - API documentation
    - DEPLOYMENT.md - Production deployment guide
    
    🎯 Happy monitoring! 🚀
    """)


if __name__ == '__main__':
    main()
