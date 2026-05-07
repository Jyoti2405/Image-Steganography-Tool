import cv2

def decode_image(image_path):
    img = cv2.imread(image_path)
    binary_data = ""

    for row in img:
        for pixel in row:
            for i in range(3):
                binary_data += format(pixel[i], '08b')[-1]

    all_bytes = [binary_data[i:i+8] for i in range(0, len(binary_data), 8)]
    decoded_data = ""

    for byte in all_bytes:
        decoded_data += chr(int(byte, 2))
        if decoded_data[-3:] == "###":
            break

    print("Hidden Message:", decoded_data[:-3])

if __name__ == "__main__":
    decode_image("encoded.png")
