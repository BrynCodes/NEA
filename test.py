while True:
    usrInput = input('Enter a string: ')
    if 5 <= len(usrInput) <= 7 and usrInput.isupper() and 420 < sum([ord(i) for i in usrInput]) < 600 and len(
            set(usrInput)) == len(list(usrInput)):
        print('Valid')
        break
    print('Invalid')
