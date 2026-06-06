for i in {1..500}; do
    python3 Bob.py &
    sleep 0.25
    python3 Alice.py
    sleep 0.25
done