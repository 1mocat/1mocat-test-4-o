"""Apply the transaction described by src/INPUT.DAT to the COBOL data files."""

from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
INPUT_PATH = BASE_DIR / "src" / "INPUT.DAT"

ACCOUNT_SIZE = 34
BOOK_SIZE = 28
TRANSACTION_SIZE = 22
INPUT_SIZE = 22


def records(path: Path, size: int) -> list[bytes]:
    """Read a sequential fixed-width file as records, without text conversion."""
    content = path.read_bytes()
    if len(content) % size:
        raise ValueError(f"{path} does not contain complete {size}-byte records")
    return [content[offset : offset + size] for offset in range(0, len(content), size)]


def replace_records(path: Path, rows: list[bytes]) -> None:
    path.write_bytes(b"".join(rows))


def main() -> None:
    input_data = INPUT_PATH.read_bytes()
    if not input_data:
        print("Error: Input file is empty")
        return

    input_record = input_data[:INPUT_SIZE].ljust(INPUT_SIZE, b" ")
    buyer = input_record[0:4]
    seller = input_record[4:8]
    book = input_record[8:12]
    amount = int(input_record[12:22].strip())

    account_rows = records(DATA_DIR / "ACCOUNTS.DAT", ACCOUNT_SIZE)
    buyer_found = seller_found = False
    for row in account_rows:
        account_id = row[0:4]
        buyer_found |= account_id == buyer
        seller_found |= account_id == seller

    book_rows = records(DATA_DIR / "BOOKS.DAT", BOOK_SIZE)
    book_found = valid_owner = False
    for row in book_rows:
        if row[0:4] == book:
            book_found = True
            if row[24:28] == seller:
                valid_owner = True

    if not (buyer_found and seller_found and book_found and valid_owner):
        print("Transaction failed due to validation errors")
        return

    updated_accounts = []
    for row in account_rows:
        balance = int(row[24:34])
        account_id = row[0:4]
        if account_id == buyer:
            balance -= amount
        if account_id == seller:
            balance += amount
        updated_accounts.append(row[:24] + f"{balance:010d}".encode("ascii"))
    replace_records(DATA_DIR / "ACCOUNTS.DAT", updated_accounts)

    updated_books = []
    for row in book_rows:
        if row[0:4] == book:
            row = row[:24] + buyer
        updated_books.append(row)
    replace_records(DATA_DIR / "BOOKS.DAT", updated_books)

    transaction = book + f"{amount:010d}".encode("ascii") + seller + buyer
    with (DATA_DIR / "TRANSACTIONS.DAT").open("ab") as output:
        output.write(transaction)

    print("Transaction completed successfully")


if __name__ == "__main__":
    main()
