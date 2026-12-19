import heapq
import json
import math
from collections import Counter

def compress():
    try:
        with open("input.txt", "r", encoding="utf-8") as file:
            text = file.read()
    except FileNotFoundError:
        print("Input file not found!")
        return
    if not text:
        print("File is empty!")
        return

    try:
        limit = float(input("Enter minimum probability (0 to 1): "))
        if not 0 <= limit <= 1:
            print("Invalid probability!")
            return
    except ValueError:
        print("Invalid input!")
        return

    freq = Counter(text)
    TotalNumOfChar = len(text)

    rare = [ch for ch in freq if freq[ch]/TotalNumOfChar <= limit]
    common = [ch for ch in freq if freq[ch]/TotalNumOfChar > limit]

    
    heap = []
    count = 0
    for ch in common:
        heapq.heappush(heap, (freq[ch], count, ch))
        count += 1
    if rare:
        heapq.heappush(heap, (sum(freq[ch] for ch in rare), count, "OTHERS"))
        count += 1

    if len(heap) == 1:
            codes = {heap[0][2]: "0"}
    else:  
        while len(heap) > 1:
            f1, _, left = heapq.heappop(heap)
            f2, _, right = heapq.heappop(heap)
            heapq.heappush(heap, (f1 + f2, count, (left, right)))
            count += 1

        
        codes = {}
        def make_codes(node, code=""):
            if isinstance(node, str):
                codes[node] = code or "0"
            else:
                make_codes(node[0], code + "0")
                make_codes(node[1], code + "1")
                
        make_codes(heap[0][2])

    
    width = max(1, math.ceil(math.log2(len(rare)))) if rare else 0

    rare_codes = {}
    for index, ch in enumerate(rare):
        rare_codes[ch] = format(index, f"0{width}b")

    
    bits = ""
    for ch in text:
        if ch in rare_codes:
            bits += codes["OTHERS"] + rare_codes[ch]
        else:
            bits += codes[ch]
    bit_length = len(bits)

    
    padding = (8 - bit_length % 8) % 8
    bits += "0" * padding

    
    binary_data = bytes(int(bits[i:i + 8], 2)
        for i in range(0, len(bits), 8))
    
    data = {"codes": codes,"rare_codes": rare_codes,
            "width": width,"bit_length": bit_length,"text_length": len(text)}

    metadata = json.dumps(data, ensure_ascii=False).encode("utf-8")
    with open("compressed.bin", "wb") as file:
        file.write(len(metadata).to_bytes(4, "big"))
        file.write(metadata)
        file.write(binary_data)

    print("\nCompression completed!")
    print("Original size in bits:", len(text.encode("utf-8")) * 8)
    print("Bits is:",bits)
    print("Compressed bits:", bit_length)
    print("Saved to:", "compressed.bin")

# ==================================================================
def decompress():
    try:
        with open("compressed.bin", "rb") as file:
            metadata_size = int.from_bytes(file.read(4), "big")
            metadata = json.loads(file.read(metadata_size).decode("utf-8"))
            binary_data = file.read()

    except (FileNotFoundError, ValueError, UnicodeDecodeError, json.JSONDecodeError):
        print("Compressed file not found or invalid!")
        return
    
    codes = metadata["codes"]
    rare_codes = metadata["rare_codes"]
    width = metadata["width"]

    # Convert binary bytes back to bits
    bits = "".join(format(byte, "08b") for byte in binary_data)
    bits = bits[:metadata["bit_length"]]

    reverse_huffnan_code = {code: symbol for symbol, code in codes.items()}
    reverse_rare_codes = {code: ch for ch, code in rare_codes.items()}
    result = []
    current = ""
    i = 0

    # Decode the bits
    while i < len(bits):
        current += bits[i]
        i += 1
        if current in reverse_huffnan_code:
            symbol = reverse_huffnan_code[current]

            if symbol == "OTHERS":
                if i + width > len(bits):
                    print("Invalid compressed data!")
                    return
                rare_code = bits[i:i + width]
                i += width

                if rare_code not in reverse_rare_codes:
                    print("Invalid rare character code!")
                    return

                result.append(reverse_rare_codes[rare_code])
            else:
                result.append(symbol)
            current = ""
    if current:
        print("Invalid compressed bit sequence!")
        return

    original_text = "".join(result)
    if len(original_text) != metadata["text_length"]:
        print("Decompression verification failed!")
        return

    with open("decompressed.txt", "w", encoding="utf-8") as file:
        file.write(original_text)

    print("\nDecompression completed!")
    print("Restored characters:", len(original_text))
    print("Saved to:", "decompressed.txt")
# ==============================================================
while True:
    print("\nHuffman Compression")
    print("1. Compress")
    print("2. Decompress")
    print("3. Exit")

    choice = input("Enter input choice: ")

    if choice == "1":
        compress()
    elif choice == "2":
        decompress()
    elif choice == "3":
        break
    else:
        print("Invalid choice")