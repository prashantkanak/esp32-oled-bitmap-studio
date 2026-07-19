from PIL import Image, ImageDraw

def create_sample():
    # Create 512x512 image with a nice gradient background
    img = Image.new("RGB", (512, 512), color=(40, 40, 40))
    draw = ImageDraw.Draw(img)

    # Draw a yellow face (for face detection testing)
    # Circle bounds
    f_x1, f_y1, f_x2, f_y2 = 150, 100, 362, 312
    draw.ellipse([f_x1, f_y1, f_x2, f_y2], fill=(255, 220, 80), outline=(255, 255, 255), width=4)
    # Eyes
    draw.ellipse([210, 160, 230, 180], fill=(0, 0, 0))
    draw.ellipse([282, 160, 302, 180], fill=(0, 0, 0))
    # Smile
    draw.arc([200, 200, 312, 260], start=0, end=180, fill=(0, 0, 0), width=6)

    # Draw some shapes around
    # Rectangles & triangles
    draw.rectangle([50, 350, 200, 450], outline=(100, 200, 255), width=5)
    draw.polygon([(400, 350), (330, 470), (470, 470)], outline=(255, 100, 100), width=5)

    # Some target text
    draw.text((20, 20), "ESP32 OLED STUDIO", fill=(255, 255, 255))
    
    img.save("sample_image.png")
    print("Created sample_image.png successfully!")

if __name__ == "__main__":
    create_sample()
