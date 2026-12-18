import sys, getpass, requests, urllib3
urllib3.disable_warnings()  # XCC uses a self-signed cert

W_ID, W_NAME = 20, 80  # column widths for the output table

user = input("BMC user: ")
AUTH = (user, getpass.getpass("BMC password: "))

def firmware(bmc):
    base = f"https://{bmc}"
    inv = requests.get(f"{base}/redfish/v1/UpdateService/FirmwareInventory",
                       auth=AUTH, verify=False, timeout=15).json()
    out = []
    for m in inv["Members"]:
        item = requests.get(base + m["@odata.id"], auth=AUTH,
                            verify=False, timeout=15).json()
        out.append((item.get("Id"), item.get("Name"), item.get("Version")))
    return out

for bmc in sys.argv[1:]:
    try:
        print(f"== {bmc} ==")
        print(f"  {'ID':{W_ID}} {'NAME':{W_NAME}} VERSION")
        print(f"  {'-'*W_ID} {'-'*W_NAME} {'-'*7}")
        for fid, name, ver in firmware(bmc):
            print(f"  {fid:{W_ID}} {name:{W_NAME}} {ver}")
    except requests.RequestException as e:
        print(f"  ERROR: {e}")
