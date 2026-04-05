from encryptor import encrypt_file, decrypt_file

encrypt_file("secret.txt", "secret.enc", "mypassword123")
decrypt_file("secret.enc", "secret_decrypted.txt", "mypassword123")