# QA role switcher

1. Start the [QA stack](../README.md) and open its home page in a fresh browser context. At the top, find **Local QA** and the current role **Guest**.
2. Choose **Administrator**. Verify the page shows **Administrator** and the ebooks.lv admin hub opens.
3. Choose **Reader** directly from the admin hub. Verify the page shows **Reader**, **My Books** includes the test purchase, and the admin hub denies access.
4. Choose **Guest**. Verify the page shows **Guest** and **My Books** asks you to sign in.
5. Open the regular sign-in page. Verify the email and password form is still available for testing the actual login flow.

The role form sends a CSRF token and the selected role to the local QA endpoint. Preset passwords stay in the container.
