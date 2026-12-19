import numpy as np 
from PIL import Image 
 
DELTA = 1   # splitting:  Y = X - delta ,  Z = X + delta 
 
# ==================- Blocks (vectors) ======================- 
def divide_into_blocks(image, bh, bw): 
    """image (H,W,C) -> blocks: one row per block (each block is a vector)""" 
    H, W, C = image.shape 
    blocks = [] 
    for r in range(0, H, bh): 
        for c in range(0, W, bw): 
            blocks.append(image[r:r+bh, c:c+bw].flatten()) 
    return np.array(blocks, dtype=float) 
 
 
def rebuild_image(blocks, H, W, C, bh, bw): 
    """blocks -> image (H,W,C)   (H and W already include the padding)""" 
    image = np.zeros((H, W, C)) 
    i = 0 
    for r in range(0, H, bh): 
        for c in range(0, W, bw): 
            image[r:r+bh, c:c+bw] = blocks[i].reshape(bh, bw, C) 
            i += 1 
    return image 
 
 
# =================- Nearest vector ======================-
def nearest_vector(blocks, codebook):
    distances = np.abs(blocks[:, None, :] 
                       - codebook[None, :, :]).sum(axis=2) # d(x,y) = Sum from 1 to n (|Xi - Yi|)

    labels = np.argmin(distances, axis=1)
    return labels


def average(blocks, labels, codebook):
    new_codebook = codebook.copy()
    for k in range(len(codebook)):
        group = blocks[labels == k]          
        if len(group) > 0:                   
            new_codebook[k] = group.mean(axis=0)
    return new_codebook
 
 
# =============- (splitting) LBG = (Linde-Buzo-Gray) =======================- 
def make_codebook(blocks, number_of_vectors): 
    codebook = blocks.mean(axis=0, keepdims=True)              # 1. first vector X = average 
    while len(codebook) < number_of_vectors: 
        codebook = np.concatenate([np.ceil(codebook) - DELTA,  # 2. split: Y = X - delta 
                                   np.floor(codebook) + DELTA])  #           Z = X + delta 
        labels = nearest_vector(blocks, codebook)              # 3. nearest vector 
        codebook = average(blocks, labels, codebook)           #    average -> new vectors 
    old_labels = None 
    while True:                                                # repeat until "No Change" 
        labels = nearest_vector(blocks, codebook) 
        if old_labels is not None and np.array_equal(labels, old_labels): 
            break 
        codebook = average(blocks, labels, codebook) 
        old_labels = labels 
    return codebook 
 
 
# ===================- Compression ================- 
def compress(image_path, bh, bw, number_of_vectors): 
    # Check if number_of_vectors is a power of 2
    if number_of_vectors < 2 or (number_of_vectors & (number_of_vectors - 1)) != 0:
        print("Error, Number of vectors must be a power of 2 (2, 4, 8, 16, 32, 64, ...)")
        return
    
    image = np.array(Image.open(image_path).convert("L"))   # color image (use "L = Luminance" for gray) 
    # image = np.array(Image.open(image_path).convert("RGB"))   # color image (use "RGB") 
    
    if image.ndim == 2: 
        image = image[:, :, None] 
    H, W, C = image.shape 
 
    # padding (repeat last row / column) so the size is a multiple of the block size 
    padded = np.pad(image, ((0, -H % bh), (0, -W % bw), (0, 0)), mode="edge") 
    blocks = divide_into_blocks(padded, bh, bw) 
 
    # build the codebook (big images: use only part of the blocks, to be fast) 
    training_blocks = blocks[::max(1, len(blocks) // 20000)] 
    codebook = np.round(make_codebook(training_blocks, number_of_vectors)).clip(0, 255) 
    labels = nearest_vector(blocks, codebook) 

 
    # ================= files =================== 
    bits = int(np.log2(number_of_vectors))  # Num of bits per label 
    bit_string = "".join(format(int(L), f"0{bits}b") 
                         for L in labels) 
    bit_string += "0" * (-len(bit_string) % 8)  # بيضيف اصفار في النهايه لو عدد البت مش من مضاعافات ال 8
    stream = bytes(int(bit_string[i:i+8], 2) 
                   for i in range(0, len(bit_string), 8)) # convert every 8 Bits to Byte
    header = np.array([H, W, C, bh, bw, number_of_vectors], dtype=np.uint32) 
    
    open("codebook.bin", "wb").write(header.tobytes() + codebook.astype(np.uint8).tobytes())
    open("compressed.bin", "wb").write(stream) 

 
    # ============= Mean Squared Error ============= 
    reconstructed = rebuild_image(codebook[labels], 
                                  len(padded), len(padded[0]), C, bh, bw)[:H, :W] 
    mse = ((image - reconstructed) ** 2).mean() 

    # # Save compressed image as PNG
    # output_path = input("Save compressed image as (example: Compressed.png): ").strip('"')
    # Image.fromarray(reconstructed[:, :, 0].astype(np.uint8)
    #                 ).save(output_path)
    # print("Compressed image saved as:", output_path)

 
    # ============= Compression Ratio ============= 
    original_size = H * W * C * 8 
    number_of_blocks = len(blocks) 
    labels_size = number_of_blocks * bits 
    CodeWordSize = bh * bw * C
    codebook_size = number_of_vectors * CodeWordSize * 8 
    total_compressed_size = codebook_size + labels_size 
    print("Original Image Size   =", original_size, "bits") 
    print("Number of Blocks      =", number_of_blocks) 
    print("Labels size           =", number_of_blocks, "*", bits, "=", labels_size, "bits") 
    print("Codebook size         =", codebook_size, "bits") 
    print("Total Compressed size =", total_compressed_size, "bits") 
    print("Compression Ratio     = %.2f : 1" % (original_size / total_compressed_size)) 
    print("Mean Squared Error    = %.3f" % mse) 
    print("Saved: codebook.bin , compressed.bin") 
 
 
# ===================- Decompression ====================- 
def decompress(output_path): 
    data = open("codebook.bin", "rb").read() 
    H, W, C, bh, bw, number_of_vectors = [int(x) for x in np.frombuffer(data[:24], dtype=np.uint32)] 
    codebook = np.frombuffer(data[24:], dtype=np.uint8).reshape(number_of_vectors, -1) 
 
    bits = int(np.log2(number_of_vectors)) 
    bit_string = "".join(format(b, "08b") 
                         for b in open("compressed.bin", "rb").read()) 
    PH, PW = H + (-H % bh), W + (-W % bw)          # size with padding 
    number_of_blocks = (PH // bh) * (PW // bw) 
    labels = [int(bit_string[i*bits:(i+1)*bits], 2) 
              for i in range(number_of_blocks)] 
 
    image = rebuild_image(codebook[labels], PH, PW, C, bh, bw)[:H, :W]   # look up + remove padding 
    image = image.astype(np.uint8) 
    Image.fromarray(image[:, :, 0] 
                    if C == 1 else image).save(output_path) 
    print("Saved:", output_path) 
 
 
# ===============- Menu ================- 
while True: 
    print("\n1) Compress\n2) Decompress\n3) Exit") 
    choice = input("Choose: ") 
    if choice == "1": 
        compress(input("Image path: ").strip('"'), 
                 int(input("Block height: ")), 
                 int(input("Block width: ")), 
                 int(input("Number of vectors (2,4,8,16...): "))) 
    elif choice == "2": 
        decompress(input("Output image name (example: out.png): ")) 
    elif choice == "3": 
        break 
    else: 
        print("Invalid choice")