from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import pandas as pd

SERVICE_ACCOUNT_FILE = "token.json"

SCOPES = ["https://www.googleapis.com/auth/spreadsheets.readonly"]

SPREADSHEET_ID = "1KtX3z2mCxdVZBBs83Wan-A-flHLsZ_cxdFN6KzbqKzU"
RANGE = "Sheet1"
def main():
    try:
        # Authenticate using the service account
        creds = service_account.Credentials.from_service_account_file(
            SERVICE_ACCOUNT_FILE, scopes=SCOPES
        )

        # Build the Sheets API client
        service = build("sheets", "v4", credentials=creds)

        # Call the Sheets API
        result = (
            service.spreadsheets()
            .values()
            .get(spreadsheetId=SPREADSHEET_ID, range=RANGE)
            .execute()
        )
        values = result.get("values", [])

        if not values:
            print("No data found.")
            return

        # Print the rows
        
        data = pd.DataFrame(values, columns=values[0])
        data = data.drop(0)
        print(data)

    except HttpError as err:
        print(f"API error: {err}")

if __name__ == "__main__":
    main()
