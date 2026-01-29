def convert_furlongs_to_smoots(furlongs):
    # 1 furlong = 201.168 meters
    # 1 smoot = 1.7018 meters
    return (furlongs * 201.168) / 1.7018

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        f = float(sys.argv[1])
        print(f"{f} furlongs is {convert_furlongs_to_smoots(f):.2f} smoots.")
