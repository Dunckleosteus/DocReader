
# Objective
To lighten occular strain when reading papers, I would like to create a [mistral worflow](https://docs.mistral.ai/getting-started/quickstarts/developer/build-a-workflow), that accepts a paper as a pdf, parses it, and reads it aloud so that I may listen along. 

The parsing: 
- Text should be unaltered
- Remove citations to make it easier to follow along

# Setup and run
To build the container: 
```
DOCKER_BUILDKIT=1 docker build --secret id=mistral_api_key,src=./api_key.txt -t mistral-workflows .
```

```shell
docker run --rm -v $(pwd):/data -w /data mistral-workflows \
  python scripts/simple.py /data/test.pdf $(cat api_key.txt) Sagall
```
Try Other Voices

## Grelutin (French, Female)
```shell
python scripts/simple.py test.pdf $API_KEY Grelutin
```

## jm (French, Male)
```shell
python scripts/simple.py test.pdf $API_KEY jm
```

## Me (English, Neutral)
```shell
python scripts/simple.py test.pdf $API_KEY Me
```
