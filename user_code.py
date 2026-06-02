print("Hola desde Pico Cartridge")

for i in range(3):
    if cartridge.should_stop():
        print("Codigo detenido desde la web")
        break
    print("Iteracion", i + 1)
