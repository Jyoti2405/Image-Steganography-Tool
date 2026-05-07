import cv2

def encode_image(image_path, secret_message, output_path):
    img = cv2.imread(image_path)
    data = secret_message + "###"
    binary_data = ''.join(format(ord(i), '08b') for i in data)

    data_index = 0
    for row in img:
        for pixel in row:
            for i in range(3):
                if data_index < len(binary_data):
                    pixel[i] = int(format(pixel[i], '08b')[:-1] + binary_data[data_index], 2)
                    data_index += 1

    cv2.imwrite(output_path, img)
    print("Message hidden successfully!")

if __name__ == "__main__":
    encode_image("input.png", "Hello World", "encoded.png")
