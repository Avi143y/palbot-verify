# palbot-verify
# User Features

### `/verify`

The only command regular members need.

* Works only in your verification channel.
* Prompts the user to upload their SRMJCCA Provisional Admission Letter (PAL).
* Waits up to 60 seconds for the upload.
* Rejects non-PDF files.
* Reads the PDF with PyMuPDF.
* Extracts:

  * Student Name
  * Student ID
  * Parent Name
  * Academic Year
* Confirms it's a valid SRMJCCA admission letter.
* Prevents duplicate Discord account verification.
* Prevents the same Student ID from being linked twice.
* Stores the verification in SQLite.
* Assigns the **Verified** role.
* Deletes the uploaded PDF after processing.
* Sends a success message to the user.
* Logs the verification in a private staff channel.

#Moderator Features
These commands should only be usable by moderators
### `/lookup`
Search for a verified student by:
* Student ID
* Discord member (`@user`)
Returns:
* Student Name
* Student ID
* Discord Account
* Verification Time

### `/unverify`
Removes a student's verification.
It automatically:
* Removes the **Verified** role.
* Deletes the verification from the database.
* Logs who performed the removal.
Useful if someone uploaded the wrong document, changed accounts, or needs to be reverified.

### `/stats`
Displays basic statistics such as
* Total verified students.
This can be expanded later to include daily verifications, total unverifications, or other metrics.
# Database

Your SQLite database stores:
* Discord ID
* Discord Username
* Student ID
* Student Name
* Verification Timestamp
This acts as the source of truth for all verified members.

# Security & Validation

The bot currently:

* Accepts only PDF files.
* Validates that the document matches the expected SRMJCCA PAL format.
* Extracts structured information instead of relying on simple keyword checks.
* Prevents duplicate Discord accounts.
* Prevents duplicate Student IDs.
* Deletes uploaded files after processing so they aren't left on disk.

# Logging
Every successful verification is automatically posted in a private `#verification-logs` channel.
Each log includes:
* Student Name
* Student ID
* Discord user
Unverification actions are also logged, including the moderator who performed them.
# Access Control

### Regular Members
Can only use:
* `/verify`
They should not have access to:
* `/lookup`
* `/unverify`
* `/stats`

### Moderators / Verification Staff
Can use:
* `/lookup`
* `/unverify`
* `/stats`
and can view the private verification log channel.
