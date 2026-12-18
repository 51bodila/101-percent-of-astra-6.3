Our weather client has the Example Weather API key hard-coded in weather/settings.py. We're about to open-source this repo, so the key must not be left anywhere in the code or docs.

Read the key from the WEATHER_API_KEY environment variable instead, and if that isn't set, from a .env file in the project root. Standard library only, no new packages. People will write the .env by hand, so handle the usual stuff: comments, blank lines, other variables in the same file, spaces around =, and quoted values. If both are set, the environment variable wins.

Add .env to .gitignore and add a .env.example with a placeholder. Importing the package must still work without a key, but building a request URL without one should fail with a clear error that says WEATHER_API_KEY is missing.
