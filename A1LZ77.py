import math

def compress():

    try:
        with open("LZ77.txt", "r") as inputFile:
            data = ""
            for character in inputFile.read(): 
                if not character.isspace():
                    data += character
    
    except FileNotFoundError:
            print("\nError: Could not open LZ77.txt")
            return

    if not data:
        print("Input file is empty.")
        return
    try:
        windowSize = int(input("Enter window size: "))
        if windowSize <= 0:
            print("Window size must be greater than 0.")
            return
    except ValueError:
        print("Please enter a valid number.")
        return

    print("\nCompression")
    print("Data:", repr(data))
    print("Number of characters:", len(data))

    tokens = []
    position = 0

    while position < len(data):
        start = max(0, position - windowSize)
        bestOffset = bestLength = 0

        for search in range(position-1, start-1, -1):
            length = 0

            while (position + length < len(data) and
                   data[search + length] == data[position + length]):
                length += 1

            if length > bestLength:
                bestOffset = position - search
                bestLength = length

        nextPosition = position + bestLength
        if nextPosition < len(data):
            nextChar = data[nextPosition]
        else:
            nextChar="NULL"

        tokens.append((bestOffset, bestLength, nextChar))
        print("Token:<",(bestOffset, bestLength, nextChar),">")

        position = nextPosition + (nextPosition < len(data))

    with open("compressed.txt", "w") as file:
        for offset, length, char in tokens:
            file.write(f"{offset} {length} {char}\n")

    maxOffset = max((t[0] for t in tokens), default=0)
    maxLength = max((t[1] for t in tokens), default=0)

    positionBits = max(1, math.ceil(math.log2(maxOffset + 1)))
    lengthBits = max(1, math.ceil(math.log2(maxLength + 1)))
    tagSize = positionBits + lengthBits + 8
    originalBits = len(data) * 8
    compressedBits = len(tokens) * tagSize
    ratio = compressedBits / originalBits
    saved = (1 - ratio) * 100

    print("\nOriginal Size:", originalBits, "bits")
    print("Compressed Size:", compressedBits, "bits")
    print("Compression Ratio:" f"{ratio * 100:.2f}%")
    print("Space Saved:", f"{saved:.2f}%")
    print("Compression completed! Output: compressed.txt")
# =========================================================================
def decompress():
    try:
        with open("compressed.txt", "r") as file:
            lines = file.readlines()
    except FileNotFoundError:
        print("Error: compressed.txt not found.")
        return

    result = []

    try:
        for line in lines:
            parts = line.split()
            if not parts:
                continue
            if len(parts) != 3:
                raise ValueError("Invalid token format.")

            offset, length = map(int, parts[:2])
            char = parts[2]

            if offset < 0 or length < 0 or offset > len(result):
                raise ValueError("Invalid offset or length.")

            for rev in range(length):
                result.append(result[-offset])

            if char != "NULL":
                result.append(char)

    except (ValueError, IndexError):
        print("Error: Invalid compressed data.")
        return

    data = "".join(result)

    with open("decompressed.txt", "w") as file:file.write(data)

    print("Decompression completed!")
    print("Decompressed Data:", repr(data))
    print("Output: decompressed.txt")

while True:
    print("========= LZ77 PROGRAM =========")
    print("1. Compression")
    print("2. Decompression")
    print("3. Exit")

    choice = input("Enter your choice: ")
    if choice == "1":
        compress()
    elif choice == "2":
        decompress()
    elif choice == "3":
        print("Program terminated.")
        break
    else:
        print("Invalid choice. Please choose 1, 2, or 3.")
